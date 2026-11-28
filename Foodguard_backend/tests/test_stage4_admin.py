import unittest
import uuid
import httpx
from httpx import ASGITransport
from sqlalchemy import select, delete

from main import app
from app.db.config import async_session, engine
from app.account.models import User
from app.credits.models import UserWallet, CreditTransaction
from app.account.utils import hash_password, create_access_token
from app.credits.services import get_or_lazy_reset_wallet


class TestStage4AdminAndCredits(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.run_id = uuid.uuid4().hex[:8]
        self.admin_email = f"stage4_admin_{self.run_id}@example.com"
        self.normal_email = f"stage4_user_{self.run_id}@example.com"
        self.target_email = f"stage4_target_{self.run_id}@example.com"
        self.unverified_admin_email = f"stage4_unver_admin_{self.run_id}@example.com"

        # Create isolated test users
        async with async_session() as session:
            admin_user = User(
                email=self.admin_email,
                hashed_password=hash_password("AdminPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=True,
            )
            normal_user = User(
                email=self.normal_email,
                hashed_password=hash_password("UserPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=False,
            )
            target_user = User(
                email=self.target_email,
                hashed_password=hash_password("TargetPass123!"),
                is_verified=True,
                is_active=True,
                is_admin=False,
            )
            unver_admin = User(
                email=self.unverified_admin_email,
                hashed_password=hash_password("AdminPass123!"),
                is_verified=False,
                is_active=True,
                is_admin=True,
            )
            session.add_all([admin_user, normal_user, target_user, unver_admin])
            await session.commit()
            await session.refresh(admin_user)
            await session.refresh(normal_user)
            await session.refresh(target_user)
            await session.refresh(unver_admin)

            self.admin_id = admin_user.id
            self.normal_id = normal_user.id
            self.target_id = target_user.id
            self.unver_admin_id = unver_admin.id

            # Initialize wallets
            await get_or_lazy_reset_wallet(self.target_id, session)
            await session.commit()

        # Generate tokens
        self.admin_token = create_access_token({"sub": str(self.admin_id)})
        self.normal_token = create_access_token({"sub": str(self.normal_id)})
        self.unver_admin_token = create_access_token({"sub": str(self.unver_admin_id)})

        self.transport = ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        # Clean up test users safely without touching persistent data
        try:
            test_ids = [self.admin_id, self.normal_id, self.target_id, self.unver_admin_id]
            async with async_session() as session:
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
    # PART D TESTS: ADMIN AUTHORIZATION & SECURITY GUARDS
    # -------------------------------------------------------------------------

    async def test_unauthenticated_requests_cannot_access_admin_data(self):
        """Unauthenticated requests must be rejected with 401 on all admin endpoints."""
        endpoints = [
            ("GET", "/api/v1/credits/admin/dashboard"),
            ("GET", "/api/v1/admin/dashboard"),
            ("GET", f"/api/v1/credits/admin/users/search?query={self.target_id}"),
            ("GET", f"/api/v1/admin/users/search?query={self.target_id}"),
            ("POST", "/api/v1/credits/admin/grant"),
            ("POST", "/api/v1/admin/credits/grant"),
        ]
        for method, ep in endpoints:
            if method == "GET":
                resp = await self.client.get(ep)
            else:
                resp = await self.client.post(ep, json={"user_id": self.target_id, "amount": 5, "reason": "Test"})
            self.assertEqual(resp.status_code, 401, f"Expected 401 for {method} {ep}, got {resp.status_code}")

    async def test_ordinary_users_cannot_access_admin_endpoints(self):
        """Ordinary users (is_admin=False) must receive HTTP 403 Forbidden on all admin endpoints."""
        headers = {"Authorization": f"Bearer {self.normal_token}"}

        # Dashboard check
        resp1 = await self.client.get("/api/v1/credits/admin/dashboard", headers=headers)
        self.assertEqual(resp1.status_code, 403)
        self.assertIn("Admin access required", resp1.text)

        # User search check
        resp2 = await self.client.get(f"/api/v1/credits/admin/users/search?query={self.target_id}", headers=headers)
        self.assertEqual(resp2.status_code, 403)
        self.assertIn("Admin access required", resp2.text)

        # Grant check
        resp3 = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 10, "reason": "Hacking attempt"},
        )
        self.assertEqual(resp3.status_code, 403)
        self.assertIn("Admin access required", resp3.text)

    async def test_authorized_admin_can_view_dashboard(self):
        """Authorized admins receive aggregated user and credit counts, recent predictions and transactions."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        resp = await self.client.get("/api/v1/credits/admin/dashboard", headers=headers)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        # Check required fields
        self.assertIn("total_users", data)
        self.assertIn("verified_users", data)
        self.assertIn("unverified_users", data)
        self.assertIn("total_daily_credits", data)
        self.assertIn("total_bonus_credits", data)
        self.assertIn("total_credits", data)
        self.assertIn("recent_predictions", data)
        self.assertIn("recent_transactions", data)

        self.assertGreaterEqual(data["total_users"], 4)
        self.assertGreaterEqual(data["verified_users"], 3)
        self.assertGreaterEqual(data["unverified_users"], 1)

        # Also verify alias /api/v1/admin/dashboard
        resp_alias = await self.client.get("/api/v1/admin/dashboard", headers=headers)
        self.assertEqual(resp_alias.status_code, 200)
        self.assertEqual(resp_alias.json()["total_users"], data["total_users"])

    async def test_admin_user_search_by_id_and_email(self):
        """Authorized admin can search users by ID or email and view balances without leaking passwords."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}

        # Search by ID
        resp_id = await self.client.get(f"/api/v1/credits/admin/users/search?query={self.target_id}", headers=headers)
        self.assertEqual(resp_id.status_code, 200)
        results = resp_id.json()
        self.assertEqual(len(results), 1)
        target_res = results[0]
        self.assertEqual(target_res["user_id"], self.target_id)
        self.assertEqual(target_res["email"], self.target_email)
        self.assertEqual(target_res["daily_credits_remaining"], 5)
        self.assertEqual(target_res["bonus_credits_remaining"], 0)
        self.assertEqual(target_res["credits_remaining"], 5)
        # Ensure password hash is NOT exposed
        self.assertNotIn("hashed_password", target_res)
        self.assertNotIn("password", target_res)

        # Search by email substring
        resp_email = await self.client.get(f"/api/v1/admin/users/search?query={self.run_id}", headers=headers)
        self.assertEqual(resp_email.status_code, 200)
        found_emails = [u["email"] for u in resp_email.json()]
        self.assertIn(self.target_email, found_emails)
        self.assertIn(self.normal_email, found_emails)

    # -------------------------------------------------------------------------
    # PART D TESTS: ADMINISTRATIVE BONUS CREDIT GRANTS & LEDGER INTEGRITY
    # -------------------------------------------------------------------------

    async def test_authorized_admin_can_grant_bonus_credits(self):
        """Admin can grant bonus credits: ledger records admin_id, resulting balance, and maintains invariant."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        payload = {
            "user_id": self.target_id,
            "amount": 15,
            "reason": "Stage 4 Verified Compensation Grant",
        }
        resp = await self.client.post("/api/v1/credits/admin/grant", headers=headers, json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        self.assertTrue(data["success"])
        self.assertEqual(data["user_id"], self.target_id)
        self.assertEqual(data["amount_granted"], 15)
        self.assertEqual(data["credit_type"], "BONUS")
        self.assertEqual(data["daily_credits_remaining"], 5)  # Daily quota untouched!
        self.assertEqual(data["bonus_credits_remaining"], 15)
        self.assertEqual(data["credits_remaining"], 20)  # 5 + 15 = 20
        self.assertEqual(data["admin_id"], self.admin_id)
        self.assertIsNotNone(data["transaction_id"])

        # Check DB ledger and wallet directly
        async with async_session() as session:
            wallet = (await session.scalars(select(UserWallet).where(UserWallet.user_id == self.target_id))).first()
            self.assertIsNotNone(wallet)
            self.assertEqual(wallet.daily_credits_remaining, 5)
            self.assertEqual(wallet.bonus_credits_remaining, 15)
            self.assertEqual(wallet.credits_remaining, 20)
            self.assertEqual(wallet.credits_remaining, wallet.daily_credits_remaining + wallet.bonus_credits_remaining)

            stmt = select(CreditTransaction).where(
                CreditTransaction.user_id == self.target_id,
                CreditTransaction.reason == "Stage 4 Verified Compensation Grant",
            )
            tx = (await session.scalars(stmt)).first()
            self.assertIsNotNone(tx)
            self.assertEqual(tx.amount, 15)
            self.assertEqual(tx.credit_type, "BONUS")
            self.assertEqual(tx.admin_id, self.admin_id)
            self.assertEqual(tx.balance_after, 20)

    async def test_invalid_amounts_and_nonexistent_users_are_rejected(self):
        """Zero/negative amounts and nonexistent user IDs must be rejected safely."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}

        # 1. Nonexistent user
        resp_404 = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": 99999999, "amount": 10, "reason": "Nonexistent user grant"},
        )
        self.assertEqual(resp_404.status_code, 404)
        self.assertIn("does not exist", resp_404.text)

        # 2. Zero amount
        resp_zero = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 0, "reason": "Zero amount"},
        )
        self.assertIn(resp_zero.status_code, [400, 422])

        # 3. Negative amount
        resp_neg = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": -10, "reason": "Negative amount deduction attempt"},
        )
        self.assertIn(resp_neg.status_code, [400, 422])

        # 4. Empty reason
        resp_empty_reason = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 5, "reason": ""},
        )
        self.assertIn(resp_empty_reason.status_code, [400, 422])

    async def test_unverified_admin_cannot_grant_credits(self):
        """Unverified admin accounts are prevented from executing credit grants."""
        headers = {"Authorization": f"Bearer {self.unver_admin_token}"}
        resp = await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 10, "reason": "Unverified admin attempt"},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertIn("verified", resp.text.lower())

    async def test_wallet_totals_remain_synchronized(self):
        """Invariant credits_remaining = daily_credits_remaining + bonus_credits_remaining holds."""
        headers = {"Authorization": f"Bearer {self.admin_token}"}
        # Grant 1st time
        await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 7, "reason": "Grant 1"},
        )
        # Grant 2nd time
        await self.client.post(
            "/api/v1/credits/admin/grant",
            headers=headers,
            json={"user_id": self.target_id, "amount": 3, "reason": "Grant 2"},
        )

        async with async_session() as session:
            wallet = (await session.scalars(select(UserWallet).where(UserWallet.user_id == self.target_id))).first()
            self.assertEqual(wallet.daily_credits_remaining, 5)
            self.assertEqual(wallet.bonus_credits_remaining, 10)
            self.assertEqual(wallet.credits_remaining, 15)
            self.assertEqual(wallet.sync_total(), 15)

    async def test_frontend_admin_elements_rendered(self):
        """Portal index page delivers the Stage 4 Admin Dashboard modal, tables, and desk."""
        resp = await self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("adminModalOverlay", resp.text)
        self.assertIn("btn-admin-nav", resp.text)
        self.assertIn("Administrative Credit Desk", resp.text)
        self.assertIn("adminTransactionsTableBody", resp.text)
        self.assertIn("adminPredictionsTableBody", resp.text)

