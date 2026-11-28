import asyncio
import unittest
from unittest.mock import patch, AsyncMock
import httpx
from httpx import ASGITransport
from sqlalchemy import select, delete

from main import app
from app.db.config import async_session, engine
from app.account.models import User, RefreshToken
from app.account.utils import (
    hash_password,
    create_access_token,
    create_password_reset_token,
    create_email_verification_token
)


class TestAuthenticationSystem(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        # Clean up test accounts before each test
        async with async_session() as session:
            await session.execute(
                delete(RefreshToken).where(
                    RefreshToken.user_id.in_(
                        select(User.id).where(
                            User.email.in_([
                                "test_reg@example.com",
                                "test_local@example.com",
                                "test_google_new@example.com",
                                "test_link@example.com",
                                "test_admin@example.com"
                            ])
                        )
                    )
                )
            )
            await session.execute(
                delete(User).where(
                    User.email.in_([
                        "test_reg@example.com",
                        "test_local@example.com",
                        "test_google_new@example.com",
                        "test_link@example.com",
                        "test_admin@example.com"
                    ])
                )
            )
            await session.commit()

        self.transport = ASGITransport(app=app)
        self.client = httpx.AsyncClient(transport=self.transport, base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        await engine.dispose()

    # ---------------------------------------------------------
    # A. Existing Email/Password Registration
    # ---------------------------------------------------------
    async def test_a_registration(self):
        with patch("app.account.services.send_email", new_callable=AsyncMock) as mock_email:
            res = await self.client.post("/api/account/register", json={
                "email": "test_reg@example.com",
                "password": "Password123"
            })
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["email"], "test_reg@example.com")
            self.assertFalse(data["is_verified"])
            self.assertFalse(data["is_admin"])

            # Verify in DB
            async with async_session() as session:
                user = (await session.scalars(select(User).where(User.email == "test_reg@example.com"))).first()
                self.assertIsNotNone(user)
                self.assertIsNotNone(user.hashed_password)
                self.assertIsNone(user.google_id)

    # ---------------------------------------------------------
    # B. Existing Email/Password Login
    # ---------------------------------------------------------
    async def test_b_login(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_active=True,
                is_verified=True
            )
            session.add(user)
            await session.commit()

        res = await self.client.post("/api/account/login", json={
            "email": "test_local@example.com",
            "password": "Password123"
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn("access_token", res.cookies)
        self.assertIn("refresh_token", res.cookies)

    # ---------------------------------------------------------
    # C. Existing /me Endpoint
    # ---------------------------------------------------------
    async def test_c_me(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_active=True,
                is_verified=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            user_id = user.id

        token = create_access_token({"sub": str(user_id)})
        self.client.cookies.set("access_token", token)

        res = await self.client.get("/api/account/me")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["email"], "test_local@example.com")

    # ---------------------------------------------------------
    # D. Existing Refresh Token
    # ---------------------------------------------------------
    async def test_d_refresh(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_active=True,
                is_verified=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

            from app.account.utils import create_tokens
            tokens = await create_tokens(session, user)

        self.client.cookies.set("refresh_token", tokens["refresh_token"])
        res = await self.client.post("/api/account/refresh")
        self.assertEqual(res.status_code, 200)
        self.assertIn("access_token", res.cookies)
        self.assertIn("refresh_token", res.cookies)

    # ---------------------------------------------------------
    # E. Existing Logout
    # ---------------------------------------------------------
    async def test_e_logout(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_active=True,
                is_verified=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

            from app.account.utils import create_tokens
            tokens = await create_tokens(session, user)

        self.client.cookies.set("access_token", tokens["access_token"])
        self.client.cookies.set("refresh_token", tokens["refresh_token"])

        res = await self.client.post("/api/account/logout")
        self.assertEqual(res.status_code, 200)

        # In DB, refresh token must be revoked
        async with async_session() as session:
            rf = (await session.scalars(select(RefreshToken).where(RefreshToken.token == tokens["refresh_token"]))).first()
            self.assertTrue(rf.revoked)

    # ---------------------------------------------------------
    # F. Google Login Route Initiation
    # ---------------------------------------------------------
    async def test_f_google_login_redirect(self):
        res = await self.client.get("/api/account/google/login", follow_redirects=False)
        # Should return a redirect to Google
        self.assertIn(res.status_code, [302, 303, 307])
        location = res.headers.get("location", "")
        self.assertIn("accounts.google.com", location)
        self.assertIn("scope=openid", location)
        self.assertIn("response_type=code", location)

    # ---------------------------------------------------------
    # G & H. New Google User Creation via Callback
    # ---------------------------------------------------------
    async def test_gh_new_google_user_creation(self):
        mock_token = {
            "userinfo": {
                "sub": "google-sub-12345",
                "email": "test_google_new@example.com",
                "email_verified": True,
                "name": "Google Test User"
            }
        }

        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth, \
             patch("app.account.google_auth.utils.oauth.google.parse_id_token", new_callable=AsyncMock) as mock_parse:
            mock_auth.return_value = mock_token

            res = await self.client.get("/api/account/google/callback", follow_redirects=False)
            self.assertEqual(res.status_code, 303)
            self.assertEqual(res.headers.get("location"), "/api/account/google/test-ui/profile")
            self.assertIn("access_token", res.cookies)
            self.assertIn("refresh_token", res.cookies)

            # Check DB
            async with async_session() as session:
                user = (await session.scalars(select(User).where(User.google_id == "google-sub-12345"))).first()
                self.assertIsNotNone(user)
                self.assertEqual(user.email, "test_google_new@example.com")
                self.assertIsNone(user.hashed_password)  # No fake password
                self.assertTrue(user.is_verified)
                self.assertTrue(user.is_active)
                self.assertFalse(user.is_admin)

    # ---------------------------------------------------------
    # I & K. Existing Google User Login & Duplicate Login
    # ---------------------------------------------------------
    async def test_ik_existing_google_user_login(self):
        # Pre-create Google user
        async with async_session() as session:
            user = User(
                email="test_google_new@example.com",
                google_id="google-sub-12345",
                hashed_password=None,
                is_verified=True,
                is_active=True,
                is_admin=False
            )
            session.add(user)
            await session.commit()

        mock_token = {
            "userinfo": {
                "sub": "google-sub-12345",
                "email": "test_google_new@example.com",
                "email_verified": True
            }
        }

        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth:
            mock_auth.return_value = mock_token

            res = await self.client.get("/api/account/google/callback", follow_redirects=False)
            self.assertEqual(res.status_code, 303)
            self.assertIn("access_token", res.cookies)
            self.assertIn("refresh_token", res.cookies)

    # ---------------------------------------------------------
    # J. Safe Account Linking (Existing local user with matching verified Google email)
    # ---------------------------------------------------------
    async def test_j_safe_account_linking(self):
        # Pre-create local user with password
        async with async_session() as session:
            user = User(
                email="test_link@example.com",
                hashed_password=hash_password("Password123"),
                is_verified=False,
                is_active=True,
                google_id=None
            )
            session.add(user)
            await session.commit()

        mock_token = {
            "userinfo": {
                "sub": "google-sub-link-999",
                "email": "test_link@example.com",
                "email_verified": True
            }
        }

        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth:
            mock_auth.return_value = mock_token

            res = await self.client.get("/api/account/google/callback", follow_redirects=False)
            self.assertEqual(res.status_code, 303)

            # Check DB: user should now have google_id linked and be verified
            async with async_session() as session:
                updated_user = (await session.scalars(select(User).where(User.email == "test_link@example.com"))).first()
                self.assertEqual(updated_user.google_id, "google-sub-link-999")
                self.assertIsNotNone(updated_user.hashed_password)  # Local password preserved
                self.assertTrue(updated_user.is_verified)

    # ---------------------------------------------------------
    # Account Linking Rejection: Unverified Google email
    # ---------------------------------------------------------
    async def test_unverified_google_email_rejected(self):
        async with async_session() as session:
            user = User(
                email="test_link@example.com",
                hashed_password=hash_password("Password123"),
                is_active=True,
                google_id=None
            )
            session.add(user)
            await session.commit()

        mock_token = {
            "userinfo": {
                "sub": "google-sub-attacker",
                "email": "test_link@example.com",
                "email_verified": False  # Not verified!
            }
        }

        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth:
            mock_auth.return_value = mock_token

            res = await self.client.get("/api/account/google/callback")
            self.assertEqual(res.status_code, 400)
            self.assertIn("not verified", res.text.lower())

            # DB should NOT be modified
            async with async_session() as session:
                user = (await session.scalars(select(User).where(User.email == "test_link@example.com"))).first()
                self.assertIsNone(user.google_id)

    # ---------------------------------------------------------
    # L. Invalid OAuth Callback (e.g. error=access_denied)
    # ---------------------------------------------------------
    async def test_l_oauth_error_callback(self):
        res = await self.client.get("/api/account/google/callback?error=access_denied&error_description=User+denied+access")
        self.assertEqual(res.status_code, 400)
        self.assertIn("cancelled", res.text.lower())

    # ---------------------------------------------------------
    # M. OAuth state / CSRF error
    # ---------------------------------------------------------
    async def test_m_state_mismatch_error(self):
        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth:
            mock_auth.side_effect = Exception("CSRF Warning! State not equal in request and response.")

            res = await self.client.get("/api/account/google/callback?code=fakecode&state=fakestate")
            self.assertEqual(res.status_code, 400)
            self.assertIn("invalid or expired oauth state", res.text.lower())

    # ---------------------------------------------------------
    # N. Invalid / Missing claims
    # ---------------------------------------------------------
    async def test_n_invalid_identity_claims(self):
        mock_token = {
            "userinfo": {
                "sub": "",  # Empty sub!
                "email": "test@example.com",
                "email_verified": True
            }
        }

        with patch("app.account.google_auth.utils.oauth.google.authorize_access_token", new_callable=AsyncMock) as mock_auth:
            mock_auth.return_value = mock_token

            res = await self.client.get("/api/account/google/callback")
            self.assertEqual(res.status_code, 400)
            self.assertIn("missing subject identifier", res.text.lower())

    # ---------------------------------------------------------
    # O. Google User Logout
    # ---------------------------------------------------------
    async def test_o_google_user_logout(self):
        async with async_session() as session:
            user = User(
                email="test_google_new@example.com",
                google_id="google-sub-12345",
                hashed_password=None,
                is_verified=True,
                is_active=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)

            from app.account.utils import create_tokens
            tokens = await create_tokens(session, user)

        self.client.cookies.set("access_token", tokens["access_token"])
        self.client.cookies.set("refresh_token", tokens["refresh_token"])

        res = await self.client.post("/api/account/logout")
        self.assertEqual(res.status_code, 200)

    # ---------------------------------------------------------
    # P. Existing Password Reset Functionality
    # ---------------------------------------------------------
    async def test_p_password_reset(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("OldPassword123"),
                is_verified=True,
                is_active=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            user_id = user.id

        reset_token = create_password_reset_token(user_id)

        res = await self.client.post("/api/account/verify-password-reset-token", json={
            "token": reset_token,
            "new_password": "NewPassword456"
        })
        self.assertEqual(res.status_code, 200)

        # Login with new password should now succeed
        login_res = await self.client.post("/api/account/login", json={
            "email": "test_local@example.com",
            "password": "NewPassword456"
        })
        self.assertEqual(login_res.status_code, 200)

    # ---------------------------------------------------------
    # Q. Existing Admin Protection
    # ---------------------------------------------------------
    async def test_q_admin_protection(self):
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_verified=True,
                is_active=True,
                is_admin=False
            )
            admin = User(
                email="test_admin@example.com",
                hashed_password=hash_password("Password123"),
                is_verified=True,
                is_active=True,
                is_admin=True
            )
            session.add_all([user, admin])
            await session.commit()
            await session.refresh(user)
            await session.refresh(admin)
            user_id = user.id
            admin_id = admin.id

        # Non-admin access should be 403 Forbidden
        user_token = create_access_token({"sub": str(user_id)})
        self.client.cookies.set("access_token", user_token)
        res = await self.client.get("/api/account/admin")
        self.assertEqual(res.status_code, 403)

        # Admin access should be 200 OK
        admin_token = create_access_token({"sub": str(admin_id)})
        self.client.cookies.set("access_token", admin_token)
        admin_res = await self.client.get("/api/account/admin")
        self.assertEqual(admin_res.status_code, 200)
        self.assertIn("Welcome Admin", admin_res.json()["message"])

    # ---------------------------------------------------------
    # Test UI Pages
    # ---------------------------------------------------------
    async def test_ui_pages(self):
        # 1. Login UI page
        res = await self.client.get("/api/account/google/test-ui/login")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Continue with Google", res.text)
        self.assertIn("FoodGuard", res.text)

        # 2. Profile UI page unauthenticated -> redirects to login
        res_profile_anon = await self.client.get("/api/account/google/test-ui/profile", follow_redirects=False)
        self.assertEqual(res_profile_anon.status_code, 303)
        self.assertEqual(res_profile_anon.headers.get("location"), "/api/account/google/test-ui/login")

        # 3. Profile UI page authenticated -> 200 OK with user info
        async with async_session() as session:
            user = User(
                email="test_local@example.com",
                hashed_password=hash_password("Password123"),
                is_verified=True,
                is_active=True
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
            user_id = user.id

        token = create_access_token({"sub": str(user_id)})
        self.client.cookies.set("access_token", token)

        res_profile = await self.client.get("/api/account/google/test-ui/profile")
        self.assertEqual(res_profile.status_code, 200)
        self.assertIn("test_local@example.com", res_profile.text)
        self.assertIn("User Account & Daily Quota", res_profile.text)
        self.assertIn("Verified", res_profile.text)

        # 4. Result UI page
        res_result = await self.client.get("/api/account/google/test-ui/result")
        self.assertEqual(res_result.status_code, 200)
        self.assertIn("Operation Complete", res_result.text)


if __name__ == "__main__":
    unittest.main()
