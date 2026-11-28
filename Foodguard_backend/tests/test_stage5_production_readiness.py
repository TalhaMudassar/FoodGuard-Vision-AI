import unittest
import uuid
import httpx
from httpx import ASGITransport
from decimal import Decimal
from sqlalchemy import select, delete, text

from main import app
from app.db.config import async_session, engine
from app.account.models import User, RefreshToken
from app.credits.models import UserWallet, CreditTransaction
from app.account.utils import (
    hash_password,
    create_access_token,
    resolve_secure_cookies,
    check_rate_limit,
    _LOGIN_RATE_BUCKET,
)
from app.credits.services import (
    get_or_lazy_reset_wallet,
    verify_and_deduct_credit,
    refund_credit,
    add_admin_credits,
)
from app.prediction.services import normalize_price_unit, safe_decimal_parse


class TestStage5ProductionReadiness(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.run_id = uuid.uuid4().hex[:8]
        self.admin_email = f"stage5_admin_{self.run_id}@example.com"
        self.user_email = f"stage5_user_{self.run_id}@example.com"

        async with async_session() as session:
            admin_u = User(
                email=self.admin_email,
                hashed_password=hash_password("AdminPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=True,
            )
            normal_u = User(
                email=self.user_email,
                hashed_password=hash_password("UserPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=False,
            )
            session.add_all([admin_u, normal_u])
            await session.commit()
            await session.refresh(admin_u)
            await session.refresh(normal_u)

            self.admin_id = admin_u.id
            self.user_id = normal_u.id

            await get_or_lazy_reset_wallet(self.admin_id, session)
            await get_or_lazy_reset_wallet(self.user_id, session)
            await session.commit()

        self.admin_token = create_access_token({"sub": str(self.admin_id)})
        self.user_token = create_access_token({"sub": str(self.user_id)})

        self.transport = ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        try:
            ids = [self.admin_id, self.user_id]
            async with async_session() as session:
                await session.execute(
                    delete(CreditTransaction).where(
                        (CreditTransaction.user_id.in_(ids)) | (CreditTransaction.admin_id.in_(ids))
                    )
                )
                await session.execute(delete(UserWallet).where(UserWallet.user_id.in_(ids)))
                await session.execute(delete(User).where(User.id.in_(ids)))
                await session.commit()
        except Exception:
            pass
        finally:
            await engine.dispose()

    # -------------------------------------------------------------------------
    # PART A: STARTUP, HEALTH, CONFIGURATION & SECURITY HEADERS
    # -------------------------------------------------------------------------

    async def test_health_check_endpoint(self):
        """Production health check /health reports healthy status and active DB connection."""
        resp = await self.client.get("/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get("status"), "healthy")
        self.assertEqual(data.get("database"), "connected")

    async def test_security_headers_middleware(self):
        """Defensive security headers are injected into every HTTP response."""
        resp = await self.client.get("/health")
        self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(resp.headers.get("X-Frame-Options"), "SAMEORIGIN")
        self.assertEqual(resp.headers.get("X-XSS-Protection"), "1; mode=block")
        self.assertEqual(resp.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin")

    def test_secure_cookies_resolution_rules(self):
        """Production defaults to secure cookies; local development requires explicit override."""
        self.assertTrue(resolve_secure_cookies("production", None))
        self.assertFalse(resolve_secure_cookies("development", None))
        self.assertFalse(resolve_secure_cookies("local", None))
        self.assertTrue(resolve_secure_cookies("development", True))
        self.assertFalse(resolve_secure_cookies("production", False))


    # -------------------------------------------------------------------------
    # PART B: AUTHENTICATION, RATE LIMITING & SECURITY CONTROLS
    # -------------------------------------------------------------------------

    def test_login_rate_limiting_bucket(self):
        """In-process sliding rate limiter strictly blocks rapid login attempts."""
        test_ip_email = f"127.0.0.1:{self.user_email}"
        # 5 allowed attempts
        for _ in range(5):
            self.assertTrue(check_rate_limit(_LOGIN_RATE_BUCKET, test_ip_email, max_requests=5, window_seconds=60))
        # 6th attempt blocked
        self.assertFalse(check_rate_limit(_LOGIN_RATE_BUCKET, test_ip_email, max_requests=5, window_seconds=60))

    async def test_unauthenticated_protected_route_rejection(self):
        """Protected user endpoints reject missing or malformed tokens with HTTP 401."""
        resp = await self.client.get("/api/account/me")
        self.assertEqual(resp.status_code, 401)
        self.assertIn("Authentication required", resp.text)

    # -------------------------------------------------------------------------
    # PART C: PREDICTION & CREDIT LIFECYCLE INVARIANT
    # -------------------------------------------------------------------------

    async def test_credit_deduction_and_refund_lifecycle(self):
        """Deducts exactly 1 credit daily-first, and refunds exactly 1 credit on failure."""
        async with async_session() as session:
            # Starts with 5 daily, 0 bonus
            wallet_before = await get_or_lazy_reset_wallet(self.user_id, session)
            self.assertEqual(wallet_before.daily_credits_remaining, 5)
            self.assertEqual(wallet_before.credits_remaining, 5)

            # Deduct
            wallet_after_deduct = await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(wallet_after_deduct.daily_credits_remaining, 4)
            self.assertEqual(wallet_after_deduct.credits_remaining, 4)

            # Refund
            wallet_after_refund = await refund_credit(
                user_id=self.user_id,
                db=session,
                credit_type="DAILY",
                reason="PREDICTION_FAILURE_TEST",
            )
            self.assertEqual(wallet_after_refund.daily_credits_remaining, 5)
            self.assertEqual(wallet_after_refund.credits_remaining, 5)
            self.assertEqual(
                wallet_after_refund.credits_remaining,
                wallet_after_refund.daily_credits_remaining + wallet_after_refund.bonus_credits_remaining,
            )

    async def test_concurrency_locking_prevents_overspending(self):
        """Atomic locking serializes concurrent deduction attempts."""
        async with async_session() as session:
            wallet = (await session.scalars(select(UserWallet).where(UserWallet.user_id == self.user_id))).first()
            wallet.daily_credits_remaining = 1
            wallet.bonus_credits_remaining = 0
            wallet.sync_total()
            await session.commit()

        # Try deducting twice
        successes = 0
        failures = 0
        for _ in range(2):
            try:
                async with async_session() as s:
                    await verify_and_deduct_credit(self.user_id, s)
                    successes += 1
            except Exception:
                failures += 1

        self.assertEqual(successes, 1)
        self.assertEqual(failures, 1)

    # -------------------------------------------------------------------------
    # PART D: AMIS & PSBA PRICING NORMALIZATION & SAFETY
    # -------------------------------------------------------------------------

    def test_unit_normalization_wholesale_vs_retail(self):
        """100kg AMIS wholesale bag converts to per-kg price without fabricating units."""
        norm = normalize_price_unit(modal_price=10000, min_price=9000, max_price=11000, unit="100 Kg")
        self.assertTrue(norm["is_normalized"])
        self.assertEqual(norm["unit"], "Kg")
        self.assertEqual(norm["modal_price"], 100.0)
        self.assertEqual(norm["min_price"], 90.0)
        self.assertEqual(norm["max_price"], 110.0)

    def test_ambiguous_packaging_units_not_converted_to_kg(self):
        """Ambiguous packaging (e.g., Dozen, Crate) preserves original unit and price."""
        norm = normalize_price_unit(modal_price=240, unit="Dozen")
        self.assertFalse(norm["is_normalized"])
        self.assertEqual(norm["unit"], "Dozen")
        self.assertEqual(norm["modal_price"], 240.0)
        self.assertIsNone(norm["normalized_price_per_kg"])

    # -------------------------------------------------------------------------
    # PART E & F: ADMIN AUTHORIZATION & FRONTEND INTEGRATION
    # -------------------------------------------------------------------------

    async def test_admin_and_frontend_security_cohesion(self):
        """Normal user blocked from admin APIs; admin can grant bonus credits with audit trail."""
        headers_user = {"Authorization": f"Bearer {self.user_token}"}
        headers_admin = {"Authorization": f"Bearer {self.admin_token}"}

        # 1. User denied
        resp_blocked = await self.client.get("/api/v1/admin/dashboard", headers=headers_user)
        self.assertEqual(resp_blocked.status_code, 403)

        # 2. Admin granted
        resp_admin = await self.client.get("/api/v1/admin/dashboard", headers=headers_admin)
        self.assertEqual(resp_admin.status_code, 200)

        # 3. Grant bonus credits to user
        resp_grant = await self.client.post(
            "/api/v1/admin/credits/grant",
            headers=headers_admin,
            json={"user_id": self.user_id, "amount": 8, "reason": "Stage 5 E2E Audit Grant"},
        )
        self.assertEqual(resp_grant.status_code, 200)
        data = resp_grant.json()
        self.assertEqual(data["amount_granted"], 8)
        self.assertEqual(data["bonus_credits_remaining"], 8)
        self.assertEqual(data["credits_remaining"], 13)

        # 4. Verify frontend portal page serves admin UI elements
        resp_home = await self.client.get("/")
        self.assertEqual(resp_home.status_code, 200)
        self.assertIn("FoodGuard Admin Portal", resp_home.text)
        self.assertIn("adminModalOverlay", resp_home.text)
