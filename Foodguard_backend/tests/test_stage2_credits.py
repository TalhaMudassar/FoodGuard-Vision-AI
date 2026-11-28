import asyncio
from datetime import date, timedelta
import unittest
from fastapi import HTTPException
from sqlalchemy import select, delete

from app.db.config import async_session, engine
from app.account.models import User
from app.account.utils import hash_password
from app.credits.models import UserWallet, CreditTransaction
from app.credits.services import (
    initialize_user_wallet,
    verify_and_deduct_credit,
    get_or_lazy_reset_wallet,
    refund_credit,
    add_admin_credits,
)
from app.credits.utils import get_today_pkt, DAILY_FREE_LIMIT


class TestStage2CreditEngine(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        """Provision clean test users for credit testing."""
        self.test_email = f"credit_test_{asyncio.get_event_loop().time()}@example.com"
        self.admin_email = f"admin_credit_{asyncio.get_event_loop().time()}@example.com"

        async with async_session() as session:
            user = User(
                email=self.test_email,
                hashed_password=hash_password("Pass123!"),
                is_verified=True,
                is_active=True,
            )
            admin = User(
                email=self.admin_email,
                hashed_password=hash_password("Pass123!"),
                is_verified=True,
                is_active=True,
                is_admin=True,
            )
            session.add_all([user, admin])
            await session.commit()
            await session.refresh(user)
            await session.refresh(admin)
            self.user_id = user.id
            self.admin_id = admin.id

    async def asyncTearDown(self):
        """Cleanup test users and dispose engine connections to prevent event loop closure errors."""
        try:
            async with async_session() as session:
                await session.execute(delete(CreditTransaction).where(CreditTransaction.user_id.in_([self.user_id, self.admin_id])))
                await session.execute(delete(UserWallet).where(UserWallet.user_id.in_([self.user_id, self.admin_id])))
                await session.execute(delete(User).where(User.id.in_([self.user_id, self.admin_id])))
                await session.commit()
        except Exception:
            pass
        finally:
            await engine.dispose()

    async def test_wallet_initialization(self):
        """Newly provisioned wallet receives 5 daily credits, 0 bonus credits, and synchronized total."""
        async with async_session() as session:
            wallet = await initialize_user_wallet(session, self.user_id)
            await session.commit()

            self.assertEqual(wallet.daily_credits_remaining, 5)
            self.assertEqual(wallet.bonus_credits_remaining, 0)
            self.assertEqual(wallet.credits_remaining, 5)
            self.assertEqual(wallet.last_reset_date, get_today_pkt())

            # Check audit ledger
            txs = (await session.scalars(select(CreditTransaction).where(CreditTransaction.user_id == self.user_id))).all()
            self.assertEqual(len(txs), 1)
            self.assertEqual(txs[0].amount, 5)
            self.assertEqual(txs[0].credit_type, "DAILY")
            self.assertEqual(txs[0].balance_after, 5)
            self.assertEqual(txs[0].reason, "INITIAL_SIGNUP_GRANT")

    async def test_lazy_midnight_reset_preserves_bonus_credits(self):
        """Lazy midnight reset restores daily credits to 5 without erasing bonus credits."""
        yesterday = get_today_pkt() - timedelta(days=1)
        async with async_session() as session:
            # Setup wallet with yesterday's reset date, 0 daily credits, and 12 bonus credits
            wallet = UserWallet(
                user_id=self.user_id,
                daily_credits_remaining=0,
                bonus_credits_remaining=12,
                credits_remaining=12,
                last_reset_date=yesterday,
            )
            session.add(wallet)
            await session.commit()

        async with async_session() as session:
            refreshed_wallet = await get_or_lazy_reset_wallet(self.user_id, session)

            self.assertEqual(refreshed_wallet.daily_credits_remaining, 5)
            # Bonus credits must never be wiped or reset!
            self.assertEqual(refreshed_wallet.bonus_credits_remaining, 12)
            self.assertEqual(refreshed_wallet.credits_remaining, 17)
            self.assertEqual(refreshed_wallet.last_reset_date, get_today_pkt())

            # Verify ledger recorded reset
            stmt = select(CreditTransaction).where(
                CreditTransaction.user_id == self.user_id,
                CreditTransaction.reason == "DAILY_MIDNIGHT_RESET"
            )
            tx = (await session.scalars(stmt)).first()
            self.assertIsNotNone(tx)
            self.assertEqual(tx.credit_type, "DAILY")
            self.assertEqual(tx.balance_after, 17)

    async def test_daily_first_deduction_order(self):
        """Deductions consume daily credits first; once daily is 0, bonus credits are consumed."""
        today = get_today_pkt()
        async with async_session() as session:
            # User with 1 daily credit and 2 bonus credits
            wallet = UserWallet(
                user_id=self.user_id,
                daily_credits_remaining=1,
                bonus_credits_remaining=2,
                credits_remaining=3,
                last_reset_date=today,
            )
            session.add(wallet)
            await session.commit()

        # 1st deduction -> consumes daily credit
        async with async_session() as session:
            w1 = await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(w1.daily_credits_remaining, 0)
            self.assertEqual(w1.bonus_credits_remaining, 2)
            self.assertEqual(w1.credits_remaining, 2)

        # 2nd deduction -> daily is 0, consumes bonus credit
        async with async_session() as session:
            w2 = await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(w2.daily_credits_remaining, 0)
            self.assertEqual(w2.bonus_credits_remaining, 1)
            self.assertEqual(w2.credits_remaining, 1)

        # 3rd deduction -> consumes remaining bonus credit
        async with async_session() as session:
            w3 = await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(w3.daily_credits_remaining, 0)
            self.assertEqual(w3.bonus_credits_remaining, 0)
            self.assertEqual(w3.credits_remaining, 0)

        # 4th deduction -> balance 0 triggers 403 Forbidden
        async with async_session() as session:
            with self.assertRaises(HTTPException) as ctx:
                await verify_and_deduct_credit(self.user_id, session)
            self.assertEqual(ctx.exception.status_code, 403)
            self.assertEqual(ctx.exception.detail["error"], "CREDIT_LIMIT_EXCEEDED")

        # Inspect audit transactions order and credit types
        async with async_session() as session:
            txs = (await session.scalars(
                select(CreditTransaction)
                .where(CreditTransaction.user_id == self.user_id)
                .order_by(CreditTransaction.id.asc())
            )).all()
            self.assertEqual(len(txs), 3)
            self.assertEqual(txs[0].credit_type, "DAILY")
            self.assertEqual(txs[0].amount, -1)
            self.assertEqual(txs[0].balance_after, 2)

            self.assertEqual(txs[1].credit_type, "BONUS")
            self.assertEqual(txs[1].amount, -1)
            self.assertEqual(txs[1].balance_after, 1)

            self.assertEqual(txs[2].credit_type, "BONUS")
            self.assertEqual(txs[2].amount, -1)
            self.assertEqual(txs[2].balance_after, 0)

    async def test_admin_credit_grant_with_audit_trail(self):
        """Admin grant adds bonus credits, records admin_id, and updates balance_after."""
        async with async_session() as session:
            await initialize_user_wallet(session, self.user_id)
            await session.commit()

        async with async_session() as session:
            w = await add_admin_credits(
                session=session,
                user_id=self.user_id,
                amount=25,
                reason="CUSTOMER_SUPPORT_PROMO",
                admin_id=self.admin_id,
                credit_type="BONUS",
            )
            self.assertEqual(w.daily_credits_remaining, 5)
            self.assertEqual(w.bonus_credits_remaining, 25)
            self.assertEqual(w.credits_remaining, 30)

            # Check audit transaction
            stmt = select(CreditTransaction).where(
                CreditTransaction.user_id == self.user_id,
                CreditTransaction.reason == "CUSTOMER_SUPPORT_PROMO"
            )
            tx = (await session.scalars(stmt)).first()
            self.assertIsNotNone(tx)
            self.assertEqual(tx.amount, 25)
            self.assertEqual(tx.credit_type, "BONUS")
            self.assertEqual(tx.admin_id, self.admin_id)
            self.assertEqual(tx.balance_after, 30)

    async def test_refund_credit_logic(self):
        """Refund restores deducted credit to appropriate bucket and logs ledger."""
        today = get_today_pkt()
        async with async_session() as session:
            wallet = UserWallet(
                user_id=self.user_id,
                daily_credits_remaining=2,
                bonus_credits_remaining=1,
                credits_remaining=3,
                last_reset_date=today,
            )
            session.add(wallet)
            await session.commit()

        # Deduct daily -> 1 daily left
        async with async_session() as session:
            await verify_and_deduct_credit(self.user_id, session)

        # Refund daily -> 2 daily restored
        async with async_session() as session:
            w_refund = await refund_credit(
                user_id=self.user_id,
                db=session,
                credit_type="DAILY",
                reason="PREDICTION_FAILED_TIMEOUT"
            )
            self.assertEqual(w_refund.daily_credits_remaining, 2)
            self.assertEqual(w_refund.credits_remaining, 3)

        # Check refund ledger
        async with async_session() as session:
            stmt = select(CreditTransaction).where(
                CreditTransaction.user_id == self.user_id,
                CreditTransaction.reason == "PREDICTION_FAILED_TIMEOUT"
            )
            tx = (await session.scalars(stmt)).first()
            self.assertIsNotNone(tx)
            self.assertEqual(tx.amount, 1)
            self.assertEqual(tx.credit_type, "DAILY")
            self.assertEqual(tx.balance_after, 3)

    async def test_concurrency_row_locking(self):
        """Simulate concurrent deductions to verify row-level locking prevents overspending."""
        today = get_today_pkt()
        async with async_session() as session:
            # Wallet with exactly 3 credits total (1 daily, 2 bonus)
            wallet = UserWallet(
                user_id=self.user_id,
                daily_credits_remaining=1,
                bonus_credits_remaining=2,
                credits_remaining=3,
                last_reset_date=today,
            )
            session.add(wallet)
            await session.commit()

        # Launch 5 concurrent deductions
        async def try_deduct():
            try:
                async with async_session() as s:
                    await verify_and_deduct_credit(self.user_id, s)
                    return True
            except HTTPException as e:
                if e.status_code == 403:
                    return False
                raise

        results = await asyncio.gather(*(try_deduct() for _ in range(5)))
        success_count = sum(1 for r in results if r is True)
        fail_count = sum(1 for r in results if r is False)

        # Exactly 3 must succeed, 2 must fail with 403
        self.assertEqual(success_count, 3)
        self.assertEqual(fail_count, 2)

        # Final wallet state must be exactly 0
        async with async_session() as session:
            final_wallet = await session.scalar(select(UserWallet).where(UserWallet.user_id == self.user_id))
            self.assertEqual(final_wallet.daily_credits_remaining, 0)
            self.assertEqual(final_wallet.bonus_credits_remaining, 0)
            self.assertEqual(final_wallet.credits_remaining, 0)


if __name__ == "__main__":
    unittest.main()
