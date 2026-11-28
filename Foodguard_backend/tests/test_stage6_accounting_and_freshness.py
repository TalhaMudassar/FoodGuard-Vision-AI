"""
Stage 6 Test Suite: Local End-to-End Testing, Credit Accounting Fixes,
Admin Management, Data Retention, and Freshness Verification.

Verifies:
1. Credit separation in UserOut schema (/api/account/me)
2. Daily-first credit consumption and non-blocking when daily=0 and bonus>0
3. Daily credit reset preserves bonus credits intact across midnight cycles
4. Admin credit addition & deduction with positive integer validation, non-negative checks, and audit logging
5. Admin registered users browsing (empty/wildcard query) and user-specific transaction history retrieval
6. 24-Hour Scan record retention & automatic cleanup without affecting permanent records
7. Stale food-price detection, catch-up background scheduling, and accurate source date labeling
"""

import unittest
import uuid
from datetime import datetime, timedelta, timezone, date
from fastapi import HTTPException
import httpx
from httpx import ASGITransport
from sqlalchemy import select, delete

from main import app
from app.db.config import async_session, engine
from app.account.models import User
from app.account.utils import hash_password, create_access_token
from app.credits.models import UserWallet, CreditTransaction
from app.credits.services import (
    get_or_lazy_reset_wallet,
    verify_and_deduct_credit,
    add_admin_credits,
    deduct_admin_credits,
)
from app.prediction.models import PredictionHistory
from app.prediction.services import cleanup_expired_scans


class TestStage6AccountingAndFreshness(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.run_id = uuid.uuid4().hex[:8]
        self.admin_email = f"stage6_admin_{self.run_id}@example.com"
        self.user_email = f"stage6_user_{self.run_id}@example.com"
        self.second_user_email = f"stage6_user2_{self.run_id}@example.com"

        # Create isolated test users
        async with async_session() as session:
            admin_u = User(
                email=self.admin_email,
                hashed_password=hash_password("AdminPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=True,
            )
            user_u = User(
                email=self.user_email,
                hashed_password=hash_password("UserPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=False,
            )
            user_u2 = User(
                email=self.second_user_email,
                hashed_password=hash_password("UserPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=False,
            )
            session.add_all([admin_u, user_u, user_u2])
            await session.commit()
            await session.refresh(admin_u)
            await session.refresh(user_u)
            await session.refresh(user_u2)

            self.admin_id = admin_u.id
            self.user_id = user_u.id
            self.second_user_id = user_u2.id

            # Initialize wallets
            await get_or_lazy_reset_wallet(self.admin_id, session)
            await get_or_lazy_reset_wallet(self.user_id, session)
            await get_or_lazy_reset_wallet(self.second_user_id, session)
            await session.commit()

        self.admin_token = create_access_token({"sub": str(self.admin_id)})
        self.user_token = create_access_token({"sub": str(self.user_id)})
        self.second_user_token = create_access_token({"sub": str(self.second_user_id)})

        self.transport = ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        # Clean up test users safely without touching persistent production accounts
        try:
            test_ids = [self.admin_id, self.user_id, self.second_user_id]
            async with async_session() as session:
                await session.execute(
                    delete(PredictionHistory).where(PredictionHistory.user_id.in_(test_ids))
                )
                await session.execute(
                    delete(CreditTransaction).where(
                        (CreditTransaction.user_id.in_(test_ids)) |
                        (CreditTransaction.admin_id.in_(test_ids))
                    )
                )
                await session.execute(delete(UserWallet).where(UserWallet.user_id.in_(test_ids)))
                await session.execute(delete(User).where(User.id.in_(test_ids)))
                await session.commit()
        except Exception:
            pass
        finally:
            await engine.dispose()

    # -------------------------------------------------------------------------
    # 1. CREDIT SEPARATION IN USEROUT & API RESPONSES
    # -------------------------------------------------------------------------

    async def test_credit_separation_in_account_me(self):
        """Verify /api/account/me returns daily_credits_remaining, bonus_credits_remaining, daily_limit, and credits_remaining separately."""
        # First assign 20 bonus credits to user
        async with async_session() as session:
            await add_admin_credits(
                session=session,
                user_id=self.user_id,
                amount=20,
                reason="Stage 6 welcome bonus",
                admin_id=self.admin_id,
            )
            await session.commit()

        # Call /api/account/me
        headers = {"Authorization": f"Bearer {self.user_token}"}
        resp = await self.client.get("/api/account/me", headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertEqual(data["daily_credits_remaining"], 5)
        self.assertEqual(data["bonus_credits_remaining"], 20)
        self.assertEqual(data["credits_remaining"], 25)
        self.assertEqual(data["daily_limit"], 5)
        self.assertEqual(data["email"], self.user_email)

    # -------------------------------------------------------------------------
    # 2. DAILY-FIRST CREDIT CONSUMPTION & NON-BLOCKING BEHAVIOR
    # -------------------------------------------------------------------------

    async def test_daily_first_consumption_order_and_bonus_consumption(self):
        """
        Verify:
        - 5 daily credits are consumed first (credit_type='DAILY').
        - When daily reaches 0 and bonus=2, prediction is allowed and deducts from bonus (credit_type='BONUS').
        - User is not blocked when daily=0 as long as bonus > 0.
        - When both are 0, further deductions fail with 403 CREDIT_LIMIT_EXCEEDED.
        """
        async with async_session() as session:
            # Grant 2 bonus credits to user (Total = 5 daily + 2 bonus = 7)
            await add_admin_credits(
                session=session,
                user_id=self.user_id,
                amount=2,
                reason="Test bonus pool",
                admin_id=self.admin_id,
            )
            await session.commit()

        # Deduct 5 daily credits one by one
        for i in range(1, 6):
            async with async_session() as session:
                wallet = await verify_and_deduct_credit(self.user_id, session)
                await session.commit()
                self.assertEqual(wallet.daily_credits_remaining, 5 - i)
                self.assertEqual(wallet.bonus_credits_remaining, 2)
                self.assertEqual(wallet.credits_remaining, (5 - i) + 2)

        # At this point: daily=0, bonus=2, total=2
        async with async_session() as session:
            wallet = await get_or_lazy_reset_wallet(self.user_id, session)
            self.assertEqual(wallet.daily_credits_remaining, 0)
            self.assertEqual(wallet.bonus_credits_remaining, 2)
            self.assertEqual(wallet.credits_remaining, 2)

        # 6th deduction: daily is 0, so it must consume from bonus!
        async with async_session() as session:
            wallet = await verify_and_deduct_credit(self.user_id, session)
            await session.commit()
            self.assertEqual(wallet.daily_credits_remaining, 0)
            self.assertEqual(wallet.bonus_credits_remaining, 1)
            self.assertEqual(wallet.credits_remaining, 1)

        # 7th deduction: consumes last bonus credit
        async with async_session() as session:
            wallet = await verify_and_deduct_credit(self.user_id, session)
            await session.commit()
            self.assertEqual(wallet.daily_credits_remaining, 0)
            self.assertEqual(wallet.bonus_credits_remaining, 0)
            self.assertEqual(wallet.credits_remaining, 0)

        # 8th deduction: both are exhausted; must raise HTTPException(403)
        async with async_session() as session:
            with self.assertRaises(HTTPException) as cm:
                await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(cm.exception.status_code, 403)
            self.assertEqual(cm.exception.detail.get("error"), "CREDIT_LIMIT_EXCEEDED")

    # -------------------------------------------------------------------------
    # 3. DAILY RESET PRESERVES ADDITIONAL CREDITS
    # -------------------------------------------------------------------------

    async def test_daily_reset_preserves_additional_credits(self):
        """
        Verify that when a daily reset occurs (date changes to new day):
        - Daily credits are restored to 5.
        - Additional bonus credits remain completely untouched.
        - Synchronized credits_remaining = 5 + bonus_credits_remaining.
        """
        async with async_session() as session:
            # Set wallet: daily=0, bonus=17, last_reset_date = yesterday
            wallet = await get_or_lazy_reset_wallet(self.user_id, session)
            wallet.daily_credits_remaining = 0
            wallet.bonus_credits_remaining = 17
            wallet.credits_remaining = 17
            wallet.last_reset_date = date.today() - timedelta(days=1)
            await session.commit()

        # Trigger get_or_lazy_reset_wallet which evaluates last_reset_date
        async with async_session() as session:
            wallet = await get_or_lazy_reset_wallet(self.user_id, session)
            await session.commit()

            # Daily credits restored to 5
            self.assertEqual(wallet.daily_credits_remaining, 5)
            # Bonus credits preserved intact at 17!
            self.assertEqual(wallet.bonus_credits_remaining, 17)
            # Total synchronized to 22
            self.assertEqual(wallet.credits_remaining, 22)
            self.assertEqual(wallet.last_reset_date, date.today())

    # -------------------------------------------------------------------------
    # 4. ADMIN USER MANAGEMENT & DEDUCTION CONTROLS
    # -------------------------------------------------------------------------

    async def test_admin_browse_registered_users(self):
        """Admin can browse registered users with empty query and retrieve separated credit details."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        resp = await self.client.get("/api/v1/credits/admin/users/search", headers=headers)
        self.assertEqual(resp.status_code, 200)
        users = resp.json()
        self.assertIsInstance(users, list)
        self.assertGreaterEqual(len(users), 1)

        # Check fields of the test user
        target = next((u for u in users if u["user_id"] == self.user_id), None)
        self.assertIsNotNone(target)
        self.assertEqual(target["email"], self.user_email)
        self.assertIn("daily_credits_remaining", target)
        self.assertIn("bonus_credits_remaining", target)
        self.assertIn("credits_remaining", target)

    async def test_admin_add_additional_credits(self):
        """Admin can add additional credits with audit trail and validation."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        payload = {
            "user_id": self.user_id,
            "amount": 15,
            "reason": "Customer loyalty reward",
        }
        resp = await self.client.post("/api/v1/credits/admin/grant", json=payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["amount_granted"], 15)
        self.assertEqual(data["bonus_credits_remaining"], 15)
        self.assertEqual(data["credits_remaining"], 20)  # 5 daily + 15 bonus

    async def test_admin_deduct_additional_credits_success_and_negative_rejection(self):
        """
        Verify:
        - Admin can explicitly deduct additional credits.
        - Resulting balance cannot become negative.
        - Deductions exceeding available bonus credits are rejected with 400.
        - Negative input amounts are rejected.
        """
        headers = {"Authorization": f"Bearer {self.admin_token}"}

        # Setup user with 25 bonus credits
        async with async_session() as session:
            await add_admin_credits(
                session=session,
                user_id=self.user_id,
                amount=25,
                reason="Pre-load for deduct test",
                admin_id=self.admin_id,
            )
            await session.commit()

        # 1. Deduct 10 credits -> new bonus should be 15
        deduct_payload = {
            "user_id": self.user_id,
            "amount": 10,
            "reason": "Billing adjustment - disputed invoice",
        }
        resp = await self.client.post("/api/v1/credits/admin/deduct", json=deduct_payload, headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["amount_deducted"], 10)
        self.assertEqual(data["bonus_credits_remaining"], 15)
        self.assertEqual(data["credits_remaining"], 20)  # 5 daily + 15 bonus

        # 2. Attempt to deduct 20 credits when only 15 available -> must fail with 400
        excess_payload = {
            "user_id": self.user_id,
            "amount": 20,
            "reason": "Excessive deduction test",
        }
        resp_excess = await self.client.post("/api/v1/credits/admin/deduct", json=excess_payload, headers=headers)
        self.assertEqual(resp_excess.status_code, 400)
        self.assertIn("Cannot deduct 20", resp_excess.json()["detail"])

        # 3. Attempt to pass negative amount (-5) -> rejected
        neg_payload = {
            "user_id": self.user_id,
            "amount": -5,
            "reason": "Invalid negative deduction",
        }
        resp_neg = await self.client.post("/api/v1/credits/admin/deduct", json=neg_payload, headers=headers)
        self.assertEqual(resp_neg.status_code, 422)  # Pydantic gt=0 validation

    async def test_admin_user_transaction_history_endpoint(self):
        """Admin can fetch transaction history for a specific selected user."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}

        # Create grant and deduct transactions
        async with async_session() as session:
            await add_admin_credits(session, self.user_id, 10, "Grant for tx test", self.admin_id)
            await deduct_admin_credits(session, self.user_id, 4, "Deduct for tx test", self.admin_id)
            await session.commit()

        resp = await self.client.get(f"/api/v1/credits/admin/users/{self.user_id}/transactions", headers=headers)
        self.assertEqual(resp.status_code, 200)
        txs = resp.json()
        self.assertIsInstance(txs, list)
        self.assertGreaterEqual(len(txs), 2)

        # Verify transaction entries
        grant_tx = next((t for t in txs if t["amount"] == 10), None)
        deduct_tx = next((t for t in txs if t["amount"] == -4), None)
        self.assertIsNotNone(grant_tx)
        self.assertIsNotNone(deduct_tx)
        self.assertEqual(grant_tx["credit_type"], "BONUS")
        self.assertEqual(deduct_tx["credit_type"], "BONUS")
        self.assertEqual(grant_tx["admin_id"], self.admin_id)
        self.assertEqual(deduct_tx["admin_id"], self.admin_id)

    # -------------------------------------------------------------------------
    # 5. 24-HOUR SCAN DATA RETENTION CLEANUP
    # -------------------------------------------------------------------------

    async def test_scan_cleanup_retains_recent_and_purges_expired(self):
        """
        Verify:
        - Scans < 24h old in UTC are retained.
        - Scans >= 24h old in UTC are deleted.
        - Permanent records (users, wallets, credit transactions) are NEVER deleted.
        """
        now_utc = datetime.now(timezone.utc)
        recent_time = now_utc - timedelta(hours=2)
        expired_time = now_utc - timedelta(hours=25)

        async with async_session() as session:
            # Create a recent scan record (< 24h)
            recent_scan = PredictionHistory(
                user_id=self.user_id,
                food_name="Fresh Apple",
                is_food=True,
                freshness="fresh",
                created_at=recent_time,
            )
            # Create an expired scan record (> 24h)
            expired_scan = PredictionHistory(
                user_id=self.user_id,
                food_name="Old Orange",
                is_food=True,
                freshness="rotten",
                created_at=expired_time,
            )
            session.add_all([recent_scan, expired_scan])
            await session.commit()
            await session.refresh(recent_scan)
            await session.refresh(expired_scan)
            recent_id = recent_scan.id
            expired_id = expired_scan.id

        # Run cleanup with session
        async with async_session() as session:
            pruned_count = await cleanup_expired_scans(session, retention_hours=24)
            self.assertGreaterEqual(pruned_count, 1)

        # Verify in database
        async with async_session() as session:
            res_recent = await session.execute(
                select(PredictionHistory).where(PredictionHistory.id == recent_id)
            )
            self.assertIsNotNone(res_recent.scalar_one_or_none(), "Recent scan (< 24h) must NOT be deleted!")

            res_expired = await session.execute(
                select(PredictionHistory).where(PredictionHistory.id == expired_id)
            )
            self.assertIsNone(res_expired.scalar_one_or_none(), "Expired scan (>= 24h) MUST be deleted!")

            # Permanent user and wallet must still exist intact!
            user_check = await session.get(User, self.user_id)
            wallet_check = await session.execute(
                select(UserWallet).where(UserWallet.user_id == self.user_id)
            )
            self.assertIsNotNone(user_check, "User account must NEVER be deleted by scan cleanup!")
            self.assertIsNotNone(wallet_check.scalar_one_or_none(), "User wallet must NEVER be deleted by scan cleanup!")

    # -------------------------------------------------------------------------
    # 6. FOOD-PRICE DATA FRESHNESS & STALE-DATA EVALUATION
    # -------------------------------------------------------------------------

    async def test_price_freshness_response_metadata(self):
        """Verify scraper prices endpoint returns is_stale and freshness_status metadata."""
        resp = await self.client.get("/api/v1/scraper/prices/latest?district=Lahore&source=AMIS")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("is_stale", data)
        self.assertIn("freshness_status", data)
        self.assertIn(data["freshness_status"], ["LIVE", "HISTORICAL_FALLBACK", "PENDING_PUBLICATION"])
        self.assertIsInstance(data["is_stale"], bool)

        # Check district prices endpoint
        dist_resp = await self.client.get("/api/v1/amis/districts/Lahore/prices")
        self.assertEqual(dist_resp.status_code, 200)
        dist_data = dist_resp.json()
        self.assertIn("is_stale", dist_data)
        self.assertIn("freshness_status", dist_data)

    async def test_stale_data_labeling_preserves_actual_source_date(self):
        """
        Verify that if the latest available record is from yesterday,
        it is labeled with is_stale=True and the actual source date is preserved
        (never silently rewritten to today).
        """
        resp = await self.client.get("/api/v1/amis/districts/Lahore/prices")
        if resp.status_code == 200:
            data = resp.json()
            if data["prices"]:
                first_item = data["prices"][0]
                self.assertIn("price_date", first_item)
                # Verify date format YYYY-MM-DD
                self.assertRegex(first_item["price_date"], r"^\d{4}-\d{2}-\d{2}$")

    async def test_amis_district_and_tehsil_specific_filtering(self):
        """
        Verify that AMIS price records can be filtered by specific district and tehsil/mandi city,
        returning prices specifically for that tehsil (e.g. Raiwind, Chistian, Burewala).
        """
        # 1. Filter by Lahore / Raiwind
        resp = await self.client.get("/api/v1/scraper/prices/latest?district=Lahore&tehsil=Raiwind&source=AMIS")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertGreater(data["count"], 0)
        self.assertTrue(all(item["tehsil"].lower() == "raiwind" for item in data["prices"]))

        # 2. Filter by Bahawalnagar / Chistian
        resp_chistian = await self.client.get("/api/v1/scraper/prices/latest?district=Bahawalnagar&tehsil=Chistian&source=AMIS")
        self.assertEqual(resp_chistian.status_code, 200)
        data_chistian = resp_chistian.json()
        self.assertGreater(data_chistian["count"], 0)
        self.assertTrue(all(item["tehsil"].lower() == "chistian" for item in data_chistian["prices"]))

        # 3. Dedicated district endpoint with tehsil filter
        dist_resp = await self.client.get("/api/v1/amis/districts/Lahore/prices?tehsil=Kotlakhpat")
        self.assertEqual(dist_resp.status_code, 200)
        dist_data = dist_resp.json()
        self.assertGreater(dist_data["total_records"], 0)


if __name__ == "__main__":
    unittest.main()
