import logging
from datetime import datetime, timezone
from typing import Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .models import UserWallet, CreditTransaction
from .utils import (
    get_today_pkt,
    SUPPORT_WHATSAPP,
    SUPPORT_EMAIL,
    DAILY_FREE_LIMIT,
)

logger = logging.getLogger("foodguard.credits.services")


async def initialize_user_wallet(session: AsyncSession, user_id: int) -> UserWallet:
    """
    Allocates an initial UserWallet with 5 free daily credits, 0 bonus credits, and an audit trail.
    Safe to call repeatedly; returns existing wallet if already provisioned.
    """
    today_pkt = get_today_pkt()
    wallet = await session.scalar(
        select(UserWallet).where(UserWallet.user_id == user_id)
    )
    if wallet:
        return wallet

    wallet = UserWallet(
        user_id=user_id,
        daily_credits_remaining=DAILY_FREE_LIMIT,
        bonus_credits_remaining=0,
        credits_remaining=DAILY_FREE_LIMIT,
        last_reset_date=today_pkt,
    )
    session.add(wallet)
    session.add(
        CreditTransaction(
            user_id=user_id,
            amount=DAILY_FREE_LIMIT,
            credit_type="DAILY",
            balance_after=DAILY_FREE_LIMIT,
            reason="INITIAL_SIGNUP_GRANT",
        )
    )
    await session.flush()
    logger.info(f"[CREDITS] Initialized new wallet for user {user_id} with {DAILY_FREE_LIMIT} daily credits.")
    return wallet


def _apply_lazy_daily_reset_in_memory(wallet: UserWallet, today_pkt, db: AsyncSession) -> Optional[CreditTransaction]:
    """
    Evaluates whether wallet has crossed 00:00 Asia/Karachi time.
    If so, resets daily_credits_remaining to 5 while preserving bonus_credits_remaining untouched.
    Returns CreditTransaction audit object if reset was needed, else None.
    """
    if wallet.last_reset_date < today_pkt:
        restored = DAILY_FREE_LIMIT - wallet.daily_credits_remaining
        wallet.daily_credits_remaining = DAILY_FREE_LIMIT
        wallet.last_reset_date = today_pkt
        # Never erase bonus_credits_remaining!
        wallet.sync_total()

        tx = CreditTransaction(
            user_id=wallet.user_id,
            amount=restored if restored > 0 else DAILY_FREE_LIMIT,
            credit_type="DAILY",
            balance_after=wallet.credits_remaining,
            reason="DAILY_MIDNIGHT_RESET",
        )
        db.add(tx)
        logger.info(f"[CREDITS] Lazy midnight reset applied for user {wallet.user_id}. Daily: 5, Bonus: {wallet.bonus_credits_remaining}.")
        return tx
    return None


async def verify_and_deduct_credit(user_id: int, db: AsyncSession) -> UserWallet:
    """
    Atomic verification and deduction of 1 scan credit using row-level locking (SELECT FOR UPDATE).
    1. Lazy daily reset applied (resets daily quota to 5 at 00:00 PKT without wiping bonus credits).
    2. Enforces credit availability (HTTP 403 CREDIT_LIMIT_EXCEEDED when total balance < 1).
    3. Consumes daily credits first; if daily is exhausted, consumes permanent bonus credits.
    4. Records exact transaction audit record with credit_type and balance_after.
    """
    # 1. Fetch wallet with row-level lock (FOR UPDATE)
    wallet = (
        await db.execute(
            select(UserWallet).filter(UserWallet.user_id == user_id).with_for_update()
        )
    ).scalar_one_or_none()

    today_pkt = get_today_pkt()

    if not wallet:
        # Fallback lazy creation
        wallet = UserWallet(
            user_id=user_id,
            daily_credits_remaining=DAILY_FREE_LIMIT,
            bonus_credits_remaining=0,
            credits_remaining=DAILY_FREE_LIMIT,
            last_reset_date=today_pkt,
        )
        db.add(wallet)
        db.add(
            CreditTransaction(
                user_id=user_id,
                amount=DAILY_FREE_LIMIT,
                credit_type="DAILY",
                balance_after=DAILY_FREE_LIMIT,
                reason="INITIAL_SIGNUP_GRANT",
            )
        )
        await db.flush()

    # 2. Check and perform lazy daily reset (Asia/Karachi date check)
    _apply_lazy_daily_reset_in_memory(wallet, today_pkt, db)
    await db.flush()

    # 3. Validate total balance (daily + bonus)
    total_available = wallet.daily_credits_remaining + wallet.bonus_credits_remaining
    if total_available < 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "CREDIT_LIMIT_EXCEEDED",
                "message": "You have reached your daily limit of 5 free searches.",
                "support_whatsapp": SUPPORT_WHATSAPP,
                "support_email": SUPPORT_EMAIL,
            },
        )

    # 4. Deduct daily credits first, then bonus credits
    if wallet.daily_credits_remaining >= 1:
        wallet.daily_credits_remaining -= 1
        deducted_type = "DAILY"
    else:
        wallet.bonus_credits_remaining -= 1
        deducted_type = "BONUS"

    wallet.sync_total()

    # 5. Record audit ledger entry
    db.add(
        CreditTransaction(
            user_id=user_id,
            amount=-1,
            credit_type=deducted_type,
            balance_after=wallet.credits_remaining,
            reason="FOOD_PREDICTION",
        )
    )
    await db.commit()
    await db.refresh(wallet)
    # Store transient metadata for callers (e.g. prediction failure refunds)
    wallet.last_deducted_type = deducted_type
    logger.info(
        f"[CREDITS] Deducted 1 {deducted_type} credit for user {user_id}. "
        f"Daily left: {wallet.daily_credits_remaining}, Bonus left: {wallet.bonus_credits_remaining}, Total: {wallet.credits_remaining}."
    )
    return wallet


async def refund_credit(
    user_id: int,
    db: AsyncSession,
    credit_type: str = "DAILY",
    reason: str = "PREDICTION_FAILED_REFUND",
) -> UserWallet:
    """
    Safely refunds 1 deducted credit in the event of an upstream prediction failure or server error.
    - If bonus credit was consumed, refunds to bonus_credits_remaining.
    - If daily credit was consumed and still same PK calendar day, restores daily_credits_remaining.
    - If day rolled over since prediction, refunds as bonus credit so the user is not penalized.
    - Updates ledger with balance_after and audit reason.
    """
    wallet = (
        await db.execute(
            select(UserWallet).filter(UserWallet.user_id == user_id).with_for_update()
        )
    ).scalar_one_or_none()

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wallet for user {user_id} not found."
        )

    today_pkt = get_today_pkt()
    _apply_lazy_daily_reset_in_memory(wallet, today_pkt, db)

    refunded_type = credit_type.upper()
    if refunded_type == "BONUS":
        wallet.bonus_credits_remaining += 1
    else:
        if wallet.last_reset_date == today_pkt:
            wallet.daily_credits_remaining = min(DAILY_FREE_LIMIT, wallet.daily_credits_remaining + 1)
        else:
            # Rolled over; grant as permanent bonus credit
            wallet.bonus_credits_remaining += 1
            refunded_type = "BONUS"

    wallet.sync_total()

    db.add(
        CreditTransaction(
            user_id=user_id,
            amount=1,
            credit_type=refunded_type,
            balance_after=wallet.credits_remaining,
            reason=reason,
        )
    )
    await db.commit()
    await db.refresh(wallet)
    logger.info(
        f"[CREDITS] Refunded 1 {refunded_type} credit to user {user_id}. Reason: '{reason}'. "
        f"Total: {wallet.credits_remaining}."
    )
    return wallet


async def get_or_lazy_reset_wallet(user_id: int, db: AsyncSession) -> UserWallet:
    """
    Retrieves the wallet state without deducting credits.
    Performs lazy midnight reset if last_reset_date is prior to today PKT.
    Preserves bonus credits untouched.
    """
    today_pkt = get_today_pkt()
    wallet = await db.scalar(
        select(UserWallet).filter(UserWallet.user_id == user_id)
    )

    if not wallet:
        wallet = await initialize_user_wallet(db, user_id)
        await db.commit()
        await db.refresh(wallet)
        return wallet

    if wallet.last_reset_date < today_pkt:
        # Re-fetch with row lock to serialize concurrent read resets
        wallet = (
            await db.execute(
                select(UserWallet).filter(UserWallet.user_id == user_id).with_for_update()
            )
        ).scalar_one_or_none()
        _apply_lazy_daily_reset_in_memory(wallet, today_pkt, db)
        await db.commit()
        await db.refresh(wallet)

    return wallet


async def add_admin_credits(
    session: AsyncSession,
    user_id: int,
    amount: int,
    reason: str,
    admin_id: Optional[int] = None,
    credit_type: str = "BONUS",
) -> UserWallet:
    """
    Admin manual credit grant.
    Defaults to BONUS credits which never expire and are consumed after daily credits.
    Records admin_id in the transaction ledger for complete accountability.
    """
    today_pkt = get_today_pkt()
    wallet = (
        await session.execute(
            select(UserWallet).filter(UserWallet.user_id == user_id).with_for_update()
        )
    ).scalar_one_or_none()

    if not wallet:
        wallet = await initialize_user_wallet(session, user_id)
        await session.flush()

    _apply_lazy_daily_reset_in_memory(wallet, today_pkt, session)

    target_type = credit_type.upper() if credit_type else "BONUS"
    if target_type == "BONUS":
        wallet.bonus_credits_remaining += amount
    else:
        wallet.daily_credits_remaining += amount

    wallet.sync_total()

    session.add(
        CreditTransaction(
            user_id=user_id,
            amount=amount,
            credit_type=target_type,
            balance_after=wallet.credits_remaining,
            reason=reason or "ADMIN_MANUAL_RECHARGE",
            admin_id=admin_id,
        )
    )
    await session.commit()
    await session.refresh(wallet)
    logger.info(
        f"[CREDITS] Admin {admin_id} granted {amount} {target_type} credits to user {user_id}. "
        f"Total: {wallet.credits_remaining}."
    )
    return wallet


async def deduct_admin_credits(
    session: AsyncSession,
    user_id: int,
    amount: int,
    reason: str,
    admin_id: Optional[int] = None,
    credit_type: str = "BONUS",
) -> UserWallet:
    """
    Admin manual credit deduction.
    Deducts additional (BONUS) credits from target user.
    - Validates amount > 0.
    - Validates target user has enough bonus credits (cannot become negative).
    - Preserves daily credits untouched.
    - Records audit entry in transaction ledger with negative amount.
    """
    if amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit deduction amount must be a positive integer."
        )

    today_pkt = get_today_pkt()
    wallet = (
        await session.execute(
            select(UserWallet).filter(UserWallet.user_id == user_id).with_for_update()
        )
    ).scalar_one_or_none()

    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Wallet for user {user_id} not found."
        )

    _apply_lazy_daily_reset_in_memory(wallet, today_pkt, session)

    target_type = credit_type.upper() if credit_type else "BONUS"
    if target_type == "BONUS":
        if wallet.bonus_credits_remaining < amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot deduct {amount} additional credits. User only has {wallet.bonus_credits_remaining} additional credits."
            )
        wallet.bonus_credits_remaining -= amount
    else:
        if wallet.daily_credits_remaining < amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot deduct {amount} daily credits. User only has {wallet.daily_credits_remaining} daily credits."
            )
        wallet.daily_credits_remaining -= amount

    wallet.sync_total()

    session.add(
        CreditTransaction(
            user_id=user_id,
            amount=-amount,
            credit_type=target_type,
            balance_after=wallet.credits_remaining,
            reason=reason or "ADMIN_MANUAL_DEDUCTION",
            admin_id=admin_id,
        )
    )
    await session.commit()
    await session.refresh(wallet)
    logger.info(
        f"[CREDITS] Admin {admin_id} deducted {amount} {target_type} credits from user {user_id}. "
        f"Daily left: {wallet.daily_credits_remaining}, Bonus left: {wallet.bonus_credits_remaining}, Total: {wallet.credits_remaining}."
    )
    return wallet


async def reset_all_wallets_daily(session: AsyncSession) -> int:
    """
    Optional batch maintenance helper:
    Resets daily_credits_remaining = 5 where last_reset_date < today_pkt.
    Safely preserves bonus_credits_remaining for all users!
    """
    today_pkt = get_today_pkt()
    wallets_to_reset = (
        await session.scalars(
            select(UserWallet).where(UserWallet.last_reset_date < today_pkt).with_for_update()
        )
    ).all()

    count = 0
    for wallet in wallets_to_reset:
        _apply_lazy_daily_reset_in_memory(wallet, today_pkt, session)
        count += 1

    if count > 0:
        await session.commit()
        logger.info(f"[BATCH RESET] Refreshed daily quotas for {count} wallets for {today_pkt} PKT.")
    return count

