import io
import asyncio
import unittest
from unittest.mock import patch, AsyncMock
from decimal import Decimal
from PIL import Image
from fastapi import UploadFile, HTTPException
from sqlalchemy import select, delete

from app.db.config import async_session, engine
from app.account.models import User
from app.account.utils import hash_password
from app.credits.models import UserWallet, CreditTransaction
from app.credits.services import (
    initialize_user_wallet,
    verify_and_deduct_credit,
    refund_credit,
)
from app.credits.utils import get_today_pkt
from app.prediction.routers import analyze_food_endpoint
from app.prediction.services import (
    normalize_price_unit,
    safe_decimal_parse,
    match_commodity_price,
)
from app.prediction.schemas import (
    FoodAnalysisResponse,
    FreshnessLevel,
    Nutrients,
    LocationSummary,
    PsbaPriceSummary,
    AmisPriceSummary,
    MarketPriceSummary,
)


class TestStage3CreditRefunds(unittest.IsolatedAsyncioTestCase):
    """
    Test suite for Part A: Prediction Credit Deductions, Validation Sequencing,
    and Transaction-Safe Refunds.
    """

    async def asyncSetUp(self):
        """Provision an isolated test user and wallet in MariaDB."""
        self.test_email = f"stage3_test_{asyncio.get_event_loop().time()}@example.com"
        async with async_session() as session:
            user = User(
                email=self.test_email,
                hashed_password=hash_password("Pass123!"),
                is_verified=True,
                is_active=True,
                selected_district="Lahore",
                selected_tehsil="Lahore",
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            self.user_id = user.id
            self.user = user

            # Provision initial wallet (5 daily, 0 bonus)
            await initialize_user_wallet(session, self.user_id)
            await session.commit()

    async def asyncTearDown(self):
        """Clean up isolated test user and transactions without touching real user accounts."""
        try:
            async with async_session() as session:
                await session.execute(delete(CreditTransaction).where(CreditTransaction.user_id == self.user_id))
                await session.execute(delete(UserWallet).where(UserWallet.user_id == self.user_id))
                await session.execute(delete(User).where(User.id == self.user_id))
                await session.commit()
        except Exception:
            pass
        finally:
            await engine.dispose()

    def _create_mock_upload_file(self, content: bytes, filename: str = "test.jpg", content_type: str = "image/jpeg"):
        file_obj = io.BytesIO(content)
        return UploadFile(file=file_obj, filename=filename, size=len(content), headers={"content-type": content_type})

    def _create_valid_image_bytes(self, format_name: str = "JPEG", size=(100, 100)) -> bytes:
        img = Image.new("RGB", size, color=(0, 200, 50))
        buf = io.BytesIO()
        img.save(buf, format=format_name)
        return buf.getvalue()

    async def test_1_invalid_input_before_deduction_does_not_consume_credit(self):
        """Upload validation failure (corrupted bytes) rejects with 400 and consumes ZERO credits."""
        corrupted_payload = b"NOT_A_REAL_IMAGE_DATA_BYTES_123456"
        upload = self._create_mock_upload_file(corrupted_payload, "malicious.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Check that wallet was NOT deducted
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.daily_credits_remaining, 5)
            self.assertEqual(wallet.bonus_credits_remaining, 0)
            self.assertEqual(wallet.credits_remaining, 5)

            # Ledger must only contain the initial grant, zero deduction transactions
            txs = (await session.scalars(select(CreditTransaction).where(CreditTransaction.user_id == self.user_id))).all()
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].reason, "INITIAL_SIGNUP_GRANT")

    async def test_2_oversized_upload_before_deduction_does_not_consume_credit(self):
        """Upload exceeding 10MB ceiling triggers HTTP 413 and consumes ZERO credits."""
        eleven_mb = b"X" * (11 * 1024 * 1024)
        upload = self._create_mock_upload_file(eleven_mb, "large.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 413)

            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.credits_remaining, 5)

            txs = (await session.scalars(select(CreditTransaction).where(CreditTransaction.user_id == self.user_id))).all()
            self.assertEqual(len(txs), 1)

    @patch("app.prediction.routers.analyze_food_image")
    async def test_3_failure_after_committed_daily_deduction_refunds_one_daily_credit(self, mock_analyze):
        """Upstream AI failure (e.g. OpenAI 504 timeout) after daily deduction refunds exactly 1 DAILY credit."""
        mock_analyze.side_effect = HTTPException(status_code=504, detail="OpenAI request timed out.")

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "apple.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 504)

        # Inspect MariaDB wallet state
        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.daily_credits_remaining, 5)
            self.assertEqual(wallet.bonus_credits_remaining, 0)
            self.assertEqual(wallet.credits_remaining, 5)

            # Audit ledger must record deduction (-1) AND refund (+1)
            stmt = select(CreditTransaction).where(CreditTransaction.user_id == self.user_id).order_by(CreditTransaction.id)
            txs = (await session.scalars(stmt)).all()
            self.assertEqual(len(txs), 3)

            self.assertEqual(txs[1].reason, "FOOD_PREDICTION")
            self.assertEqual(txs[1].amount, -1)
            self.assertEqual(txs[1].credit_type, "DAILY")
            self.assertEqual(txs[1].balance_after, 4)

            self.assertEqual(txs[2].reason, "PREDICTION_REFUND")
            self.assertEqual(txs[2].amount, 1)
            self.assertEqual(txs[2].credit_type, "DAILY")
            self.assertEqual(txs[2].balance_after, 5)

    @patch("app.prediction.routers.analyze_food_image")
    async def test_4_failure_after_committed_bonus_deduction_refunds_one_bonus_credit(self, mock_analyze):
        """When daily credits are exhausted and bonus credit is consumed, upstream failure refunds 1 BONUS credit."""
        # Setup user with 0 daily credits and 3 bonus credits
        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            wallet.daily_credits_remaining = 0
            wallet.bonus_credits_remaining = 3
            wallet.sync_total()
            await session.commit()

        mock_analyze.side_effect = HTTPException(status_code=502, detail="Unable to reach OpenAI servers.")

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "orange.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 502)

        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.daily_credits_remaining, 0)
            self.assertEqual(wallet.bonus_credits_remaining, 3)
            self.assertEqual(wallet.credits_remaining, 3)

            # Audit ledger: verify refund type is BONUS
            stmt = select(CreditTransaction).where(
                CreditTransaction.user_id == self.user_id,
                CreditTransaction.reason == "PREDICTION_REFUND"
            )
            refund_tx = (await session.scalars(stmt)).first()
            self.assertIsNotNone(refund_tx)
            self.assertEqual(refund_tx.amount, 1)
            self.assertEqual(refund_tx.credit_type, "BONUS")
            self.assertEqual(refund_tx.balance_after, 3)

    async def test_5_wallet_total_remains_synchronized(self):
        """Wallet total credits_remaining must equal daily_credits_remaining + bonus_credits_remaining."""
        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            wallet.daily_credits_remaining = 3
            wallet.bonus_credits_remaining = 7
            wallet.sync_total()
            await session.commit()

            refreshed = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(refreshed.credits_remaining, refreshed.daily_credits_remaining + refreshed.bonus_credits_remaining)
            self.assertEqual(refreshed.credits_remaining, 10)

    @patch("app.prediction.routers.match_commodity_price")
    @patch("app.prediction.routers.analyze_food_image")
    async def test_6_optional_price_enrichment_failure_does_not_refund_valid_prediction(self, mock_analyze, mock_price):
        """Failure of optional market-price matcher does not refund credit when food prediction succeeds."""
        mock_analyze.return_value = FoodAnalysisResponse(
            is_food=True,
            food_name="Apple",
            freshness=FreshnessLevel.FRESH,
            freshness_explanation="Bright, firm skin with no bruising.",
            estimated_calories_per_100g=52,
            nutrients=Nutrients(protein_g=0.3, carbohydrates_g=13.8, fat_g=0.2),
            best_for=["Digestion"],
            warnings_and_tips=["Wash skin thoroughly."],
        )
        # Price matcher throws an unexpected error
        mock_price.side_effect = RuntimeError("AMIS database connection lost.")

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "apple.jpg", "image/jpeg")

        async with async_session() as session:
            response = await analyze_food_endpoint(
                session=session,
                image=upload,
                user=self.user,
            )
            # Response delivered successfully
            self.assertTrue(response.is_food)
            self.assertEqual(response.food_name, "Apple")
            self.assertIsNone(response.market_price)
            # Credit consumed: 5 - 1 = 4
            self.assertEqual(response.credits_left, 4)

        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.credits_remaining, 4)

            # Ensure NO refund transaction was created
            refund_txs = (await session.scalars(
                select(CreditTransaction).where(
                    CreditTransaction.user_id == self.user_id,
                    CreditTransaction.reason == "PREDICTION_REFUND"
                )
            )).all()
            self.assertEqual(len(refund_txs), 0)

    @patch("app.prediction.routers.analyze_food_image")
    async def test_7_successful_non_food_prediction_is_not_refunded(self, mock_analyze):
        """A valid non-food classification (e.g. user scanned keys) is a delivered prediction and is NOT refunded."""
        mock_analyze.return_value = FoodAnalysisResponse(
            is_food=False,
            message="This is not a food item. Please upload an image of a valid food item.",
        )

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "keys.jpg", "image/jpeg")

        async with async_session() as session:
            response = await analyze_food_endpoint(
                session=session,
                image=upload,
                user=self.user,
            )
            self.assertFalse(response.is_food)
            self.assertEqual(response.credits_left, 4)

        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(wallet.credits_remaining, 4)

    @patch("app.prediction.routers.analyze_food_image")
    async def test_8_prediction_failure_refunds_exactly_once(self, mock_analyze):
        """A single failed prediction triggers exactly one refund transaction without duplicates."""
        mock_analyze.side_effect = Exception("General unhandled inference crash")

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "sample.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 500)

        async with async_session() as session:
            refund_txs = (await session.scalars(
                select(CreditTransaction).where(
                    CreditTransaction.user_id == self.user_id,
                    CreditTransaction.reason == "PREDICTION_REFUND"
                )
            )).all()
            self.assertEqual(len(refund_txs), 1)

    @patch("app.prediction.routers.refund_credit")
    @patch("app.prediction.routers.analyze_food_image")
    async def test_9_refund_failure_is_surfaced_safely(self, mock_analyze, mock_refund):
        """If refund_credit itself encounters a failure, it is surfaced safely with HTTP 500."""
        mock_analyze.side_effect = HTTPException(status_code=504, detail="Timeout")
        mock_refund.side_effect = RuntimeError("Deadlock during refund commit")

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "sample.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 500)
            self.assertIn("credit refund could not be processed", ctx.exception.detail)

    async def test_10_insufficient_credit_behavior_remains_unchanged(self):
        """When user has 0 total credits, prediction fails with HTTP 403 CREDIT_LIMIT_EXCEEDED."""
        async with async_session() as session:
            wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            wallet.daily_credits_remaining = 0
            wallet.bonus_credits_remaining = 0
            wallet.sync_total()
            await session.commit()

        raw_img = self._create_valid_image_bytes("JPEG")
        upload = self._create_mock_upload_file(raw_img, "sample.jpg", "image/jpeg")

        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await analyze_food_endpoint(
                    session=session,
                    image=upload,
                    user=self.user,
                )
            self.assertEqual(ctx.exception.status_code, 403)
            self.assertEqual(ctx.exception.detail.get("error"), "CREDIT_LIMIT_EXCEEDED")


class TestStage3PriceNormalization(unittest.TestCase):
    """
    Test suite for Part B: AMIS Market-Price Normalization, Unit Conversions,
    and Strict Geographical Integrity.
    """

    def test_1_known_kilogram_price_remains_unchanged(self):
        """A known price already in 'Kg' remains identical in value and unit."""
        res = normalize_price_unit(modal_price=120.0, min_price=110.0, max_price=130.0, unit="Kg")
        self.assertEqual(res["modal_price"], 120.0)
        self.assertEqual(res["min_price"], 110.0)
        self.assertEqual(res["max_price"], 130.0)
        self.assertEqual(res["unit"], "Kg")
        self.assertTrue(res["is_normalized"])
        self.assertEqual(res["normalized_price_per_kg"], 120.0)
        self.assertEqual(res["original_price"], 120.0)
        self.assertEqual(res["original_unit"], "Kg")

    def test_2_gram_based_prices_convert_correctly(self):
        """Prices quoted in '1000g' or '1g' convert mathematically to per-kilogram."""
        # 1000g = 1 kg -> factor 1.0
        res1 = normalize_price_unit(modal_price=250.0, unit="1000g")
        self.assertEqual(res1["modal_price"], 250.0)
        self.assertEqual(res1["unit"], "Kg")
        self.assertTrue(res1["is_normalized"])

        # 1g -> multiplied by 1000 (divider 0.001)
        res2 = normalize_price_unit(modal_price=0.25, unit="1g")
        self.assertEqual(res2["modal_price"], 250.0)
        self.assertEqual(res2["unit"], "Kg")
        self.assertTrue(res2["is_normalized"])

    def test_3_metric_tonne_converts_correctly(self):
        """Prices quoted in 'Metric Tonne' (1000 kg) divide by 1000."""
        res = normalize_price_unit(modal_price=65000.0, min_price=60000.0, max_price=70000.0, unit="Metric Tonne")
        self.assertEqual(res["modal_price"], 65.0)
        self.assertEqual(res["min_price"], 60.0)
        self.assertEqual(res["max_price"], 70.0)
        self.assertEqual(res["unit"], "Kg")
        self.assertTrue(res["is_normalized"])
        self.assertEqual(res["original_price"], 65000.0)

    def test_4_maund_conversion_when_definition_confirmed(self):
        """Pakistani standard Maund (40 kg) divides by 40."""
        res1 = normalize_price_unit(modal_price=4000.0, unit="Maund")
        self.assertEqual(res1["modal_price"], 100.0)
        self.assertEqual(res1["unit"], "Kg")
        self.assertTrue(res1["is_normalized"])

        res2 = normalize_price_unit(modal_price=3600.0, unit="40 Kg")
        self.assertEqual(res2["modal_price"], 90.0)
        self.assertEqual(res2["unit"], "Kg")
        self.assertTrue(res2["is_normalized"])

    def test_5_unknown_or_ambiguous_units_not_converted(self):
        """Unknown or arbitrary units ('Tub', 'Barrel', 'Heap') are not converted to per-kg."""
        res = normalize_price_unit(modal_price=500.0, unit="Tub")
        self.assertEqual(res["modal_price"], 500.0)
        self.assertEqual(res["unit"], "Tub")
        self.assertFalse(res["is_normalized"])
        self.assertIsNone(res["normalized_price_per_kg"])
        self.assertEqual(res["original_price"], 500.0)
        self.assertEqual(res["original_unit"], "Tub")

    def test_6_packaging_and_count_units_not_converted_to_kg(self):
        """Packaging and count units (Dozen, 100 Pcs, Bag, Crate) must NOT be converted to kg."""
        for packaging_unit in ["Dozen", "100 Pcs", "Bag", "Crate", "Sack", "Piece"]:
            res = normalize_price_unit(modal_price=450.0, unit=packaging_unit)
            self.assertEqual(res["modal_price"], 450.0)
            self.assertEqual(res["unit"], packaging_unit)
            self.assertFalse(res["is_normalized"])
            self.assertIsNone(res["normalized_price_per_kg"])
            self.assertEqual(res["original_unit"], packaging_unit)

    def test_7_null_invalid_zero_and_negative_prices_handled_safely(self):
        """Null, zero, negative, and string invalid prices return None without crashing."""
        self.assertIsNone(normalize_price_unit(modal_price=None)["modal_price"])
        self.assertIsNone(normalize_price_unit(modal_price=0)["modal_price"])
        self.assertIsNone(normalize_price_unit(modal_price=-150)["modal_price"])
        self.assertIsNone(normalize_price_unit(modal_price="N/A")["modal_price"])
        self.assertIsNone(normalize_price_unit(modal_price="--")["modal_price"])
        self.assertIsNone(normalize_price_unit(modal_price="invalid_str")["modal_price"])

    def test_8_repeated_processing_does_not_double_convert(self):
        """Applying normalization repeatedly does NOT divide an already-converted rate."""
        # Wholesale rate: 11,500 Rs per 100 Kg -> 115 Rs / Kg
        first_pass = normalize_price_unit(modal_price=11500.0, min_price=11000.0, max_price=12000.0, unit="Kg / 100Kg")
        self.assertEqual(first_pass["modal_price"], 115.0)
        self.assertEqual(first_pass["unit"], "Kg")

        # Second pass with is_already_normalized=True or unit="Kg"
        second_pass = normalize_price_unit(
            modal_price=first_pass["modal_price"],
            min_price=first_pass["min_price"],
            max_price=first_pass["max_price"],
            unit=first_pass["unit"],
            is_already_normalized=True,
        )
        self.assertEqual(second_pass["modal_price"], 115.0)
        self.assertEqual(second_pass["unit"], "Kg")
        self.assertNotEqual(second_pass["modal_price"], 1.15)  # Must NOT divide again!

    def test_9_original_source_values_and_dates_preserved(self):
        """Original source prices and units are preserved alongside normalized values."""
        res = normalize_price_unit(modal_price=4500.0, min_price=4200.0, max_price=4800.0, unit="Kg / 100Kg")
        self.assertEqual(res["modal_price"], 45.0)
        self.assertEqual(res["original_price"], 4500.0)
        self.assertEqual(res["original_unit"], "Kg / 100Kg")
        self.assertTrue(res["is_normalized"])

    def test_10_safe_decimal_parser_edge_cases(self):
        """Safe Decimal parsing handles float, int, formatted strings, and rejects invalid inputs."""
        self.assertEqual(safe_decimal_parse(100), Decimal("100"))
        self.assertEqual(safe_decimal_parse("45.50"), Decimal("45.50"))
        self.assertEqual(safe_decimal_parse("Rs. 1,250.00"), Decimal("1250.00"))
        self.assertIsNone(safe_decimal_parse(None))
        self.assertIsNone(safe_decimal_parse(-1))
        self.assertIsNone(safe_decimal_parse("0"))

    def test_11_psba_price_summary_model_integrity(self):
        """PSBA retail price summary retains its schema fields and coverage level."""
        psba = PsbaPriceSummary(
            price=120.0,
            market_price=135.0,
            unit="Kg",
            recorded_date="2026-10-12",
            coverage_level="CITY",
        )
        self.assertEqual(psba.price, 120.0)
        self.assertEqual(psba.unit, "Kg")
        self.assertEqual(psba.coverage_level, "CITY")


class TestStage3LocationIntegrity(unittest.IsolatedAsyncioTestCase):
    """
    Asynchronous tests verifying that location matching does not silently fall back to Lahore.
    """

    async def asyncTearDown(self):
        await engine.dispose()

    async def test_unmatched_district_returns_none_instead_of_silent_lahore_fallback(self):
        """When an unmatched Punjab district is queried, matcher returns None instead of substituting Lahore."""
        async with async_session() as session:
            summary = await match_commodity_price(
                food_name="Wheat",
                district="NonExistentDistrict123",
                tehsil="NonExistentTehsil456",
                session=session,
            )
            # If district does not exist, AMIS price should be None, NOT Lahore's price
            self.assertIsNone(summary.amis_price)
            self.assertIsNone(summary.psba_price)
            self.assertEqual(summary.price_verdict, "Local Mandi Rate Not Currently Quoted")


if __name__ == "__main__":
    unittest.main()
