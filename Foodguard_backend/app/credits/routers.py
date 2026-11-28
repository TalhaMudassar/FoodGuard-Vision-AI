from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func, desc, or_

from app.db.config import SessionDep
from app.account.deps import get_current_user, require_admin
from app.account.models import User
from app.prediction.models import PredictionHistory
from .models import UserWallet, CreditTransaction
from .schemas import (
    WalletOut,
    CreditTransactionOut,
    ManualCreditAdjustment,
    AdminDashboardStats,
    AdminRecentPrediction,
    AdminRecentTransaction,
    AdminUserSearchResult,
    AdminCreditGrantRequest,
    AdminCreditGrantResponse,
    AdminCreditDeductRequest,
    AdminCreditDeductResponse,
)
from .services import get_or_lazy_reset_wallet, add_admin_credits, deduct_admin_credits

router = APIRouter(prefix="/api/v1/credits", tags=["Credits & Quota Engine"])
admin_router = APIRouter(prefix="/api/v1/admin", tags=["Admin Portal & Credit Operations"])


# ---------------------------------------------------------------------------
# CORE USER ENDPOINTS
# ---------------------------------------------------------------------------

@router.get("/wallet", response_model=WalletOut)
async def get_my_wallet(session: SessionDep, user: User = Depends(get_current_user)):
    """
    Returns current user's credit balance (5 free daily scans + non-expiring bonus credits).
    Lazily refreshes daily quota if past 00:00 Asia/Karachi time.
    """
    wallet = await get_or_lazy_reset_wallet(user.id, session)
    return WalletOut(
        credits_remaining=wallet.credits_remaining,
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        daily_limit=5,
        last_reset_date=wallet.last_reset_date,
    )


@router.get("/transactions", response_model=List[CreditTransactionOut])
async def get_my_transactions(session: SessionDep, user: User = Depends(get_current_user)):
    """
    Returns credit usage ledger for the authenticated user.
    """
    stmt = (
        select(CreditTransaction)
        .where(CreditTransaction.user_id == user.id)
        .order_by(CreditTransaction.created_at.desc())
        .limit(50)
    )
    result = await session.scalars(stmt)
    return result.all()


# ---------------------------------------------------------------------------
# ADMINISTRATIVE CORE HANDLERS
# ---------------------------------------------------------------------------

async def _fetch_admin_dashboard_stats(session: SessionDep, admin: User) -> AdminDashboardStats:
    """Executes server-side aggregate queries and limited activity history for admin dashboard."""
    # 1. User aggregate counts
    total_users = (await session.scalar(select(func.count(User.id)))) or 0
    verified_users = (await session.scalar(select(func.count(User.id)).where(User.is_verified == True))) or 0
    unverified_users = (await session.scalar(select(func.count(User.id)).where(User.is_verified == False))) or 0

    # 2. System circulating credit totals
    total_daily = (await session.scalar(select(func.coalesce(func.sum(UserWallet.daily_credits_remaining), 0)))) or 0
    total_bonus = (await session.scalar(select(func.coalesce(func.sum(UserWallet.bonus_credits_remaining), 0)))) or 0
    total_credits = (await session.scalar(select(func.coalesce(func.sum(UserWallet.credits_remaining), 0)))) or 0

    # 3. Recent 20 prediction scans (no sensitive payload data exposed)
    pred_stmt = (
        select(PredictionHistory)
        .order_by(desc(PredictionHistory.created_at))
        .limit(20)
    )
    preds = (await session.scalars(pred_stmt)).all()
    recent_predictions = [
        AdminRecentPrediction(
            id=p.id,
            user_id=p.user_id,
            food_name=p.food_name,
            is_food=p.is_food,
            freshness=p.freshness,
            calories_per_100g=p.calories_per_100g,
            created_at=p.created_at,
        )
        for p in preds
    ]

    # 4. Recent 20 credit transactions ledger entries
    tx_stmt = (
        select(CreditTransaction)
        .order_by(desc(CreditTransaction.created_at))
        .limit(20)
    )
    txs = (await session.scalars(tx_stmt)).all()
    recent_transactions = [
        AdminRecentTransaction(
            id=t.id,
            user_id=t.user_id,
            amount=t.amount,
            credit_type=t.credit_type,
            balance_after=t.balance_after,
            reason=t.reason,
            admin_id=t.admin_id,
            created_at=t.created_at,
        )
        for t in txs
    ]

    return AdminDashboardStats(
        total_users=total_users,
        verified_users=verified_users,
        unverified_users=unverified_users,
        total_daily_credits=total_daily,
        total_bonus_credits=total_bonus,
        total_credits=total_credits,
        recent_predictions=recent_predictions,
        recent_transactions=recent_transactions,
    )


async def _search_users_for_admin(
    session: SessionDep,
    query: Optional[str],
    admin: User,
) -> List[AdminUserSearchResult]:
    """Finds users by numeric ID, email substring, or lists registered users if query is empty."""
    clean_query = (query or "").strip()
    if not clean_query or clean_query.lower() in ("*", "all"):
        user_stmt = select(User).order_by(User.id.asc()).limit(50)
    else:
        filters = [User.email.ilike(f"%{clean_query}%")]
        if clean_query.isdigit():
            filters.append(User.id == int(clean_query))
        user_stmt = select(User).where(or_(*filters)).order_by(User.id.asc()).limit(50)

    matched_users = (await session.scalars(user_stmt)).all()

    results: List[AdminUserSearchResult] = []
    for u in matched_users:
        wallet = await get_or_lazy_reset_wallet(u.id, session)
        results.append(
            AdminUserSearchResult(
                user_id=u.id,
                email=u.email,
                is_verified=u.is_verified,
                is_active=u.is_active,
                is_admin=u.is_admin,
                daily_credits_remaining=wallet.daily_credits_remaining,
                bonus_credits_remaining=wallet.bonus_credits_remaining,
                credits_remaining=wallet.credits_remaining,
                last_reset_date=wallet.last_reset_date,
                created_at=u.created_at,
            )
        )
    return results


async def _grant_bonus_credits_for_admin(
    session: SessionDep,
    payload: AdminCreditGrantRequest,
    admin: User,
) -> AdminCreditGrantResponse:
    """Safely grants non-expiring BONUS credits to target user with strict validation and audit logging."""
    if not admin.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified administrators may grant credits.",
        )

    if payload.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit grant amount must be a positive integer.",
        )

    # Validate target user exists
    target_user = await session.scalar(select(User).where(User.id == payload.user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target user ID {payload.user_id} does not exist.",
        )

    # Add BONUS credits through existing locked transaction service
    wallet = await add_admin_credits(
        session=session,
        user_id=target_user.id,
        amount=payload.amount,
        reason=payload.reason.strip(),
        admin_id=admin.id,
        credit_type="BONUS",
    )

    # Fetch newly created ledger transaction ID
    tx_stmt = (
        select(CreditTransaction)
        .where(
            CreditTransaction.user_id == target_user.id,
            CreditTransaction.admin_id == admin.id,
        )
        .order_by(desc(CreditTransaction.id))
        .limit(1)
    )
    tx = (await session.scalars(tx_stmt)).first()

    return AdminCreditGrantResponse(
        success=True,
        message=f"Successfully granted {payload.amount} bonus credits to user {target_user.email} (ID: {target_user.id}).",
        user_id=target_user.id,
        amount_granted=payload.amount,
        credit_type="BONUS",
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        credits_remaining=wallet.credits_remaining,
        transaction_id=tx.id if tx else None,
        reason=payload.reason.strip(),
        admin_id=admin.id,
    )


async def _deduct_bonus_credits_for_admin(
    session: SessionDep,
    payload: AdminCreditDeductRequest,
    admin: User,
) -> AdminCreditDeductResponse:
    """Safely deducts non-expiring BONUS credits from target user with strict validation and audit logging."""
    if not admin.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified administrators may deduct credits.",
        )

    if payload.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit deduction amount must be a positive integer.",
        )

    # Validate target user exists
    target_user = await session.scalar(select(User).where(User.id == payload.user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target user ID {payload.user_id} does not exist.",
        )

    # Deduct BONUS credits through locked transaction service
    wallet = await deduct_admin_credits(
        session=session,
        user_id=target_user.id,
        amount=payload.amount,
        reason=payload.reason.strip(),
        admin_id=admin.id,
        credit_type="BONUS",
    )

    # Fetch newly created ledger transaction ID
    tx_stmt = (
        select(CreditTransaction)
        .where(
            CreditTransaction.user_id == target_user.id,
            CreditTransaction.admin_id == admin.id,
        )
        .order_by(desc(CreditTransaction.id))
        .limit(1)
    )
    tx = (await session.scalars(tx_stmt)).first()

    return AdminCreditDeductResponse(
        success=True,
        message=f"Successfully deducted {payload.amount} bonus credits from user {target_user.email} (ID: {target_user.id}).",
        user_id=target_user.id,
        amount_deducted=payload.amount,
        credit_type="BONUS",
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        credits_remaining=wallet.credits_remaining,
        transaction_id=tx.id if tx else None,
        reason=payload.reason.strip(),
        admin_id=admin.id,
    )


# ---------------------------------------------------------------------------
# ROUTE REGISTRATIONS (EXPOSED UNDER /api/v1/credits/admin & /api/v1/admin)
# ---------------------------------------------------------------------------

@router.get("/admin/dashboard", response_model=AdminDashboardStats)
async def get_dashboard_under_credits(
    session: SessionDep,
    admin: User = Depends(require_admin),
):
    return await _fetch_admin_dashboard_stats(session, admin)


@admin_router.get("/dashboard", response_model=AdminDashboardStats)
async def get_dashboard_root(
    session: SessionDep,
    admin: User = Depends(require_admin),
):
    return await _fetch_admin_dashboard_stats(session, admin)


@router.get("/admin/users/search", response_model=List[AdminUserSearchResult])
async def search_users_under_credits(
    session: SessionDep,
    query: Optional[str] = Query(None, description="Optional User ID or email substring; empty returns all users"),
    admin: User = Depends(require_admin),
):
    return await _search_users_for_admin(session, query, admin)


@admin_router.get("/users/search", response_model=List[AdminUserSearchResult])
async def search_users_root(
    session: SessionDep,
    query: Optional[str] = Query(None, description="Optional User ID or email substring; empty returns all users"),
    admin: User = Depends(require_admin),
):
    return await _search_users_for_admin(session, query, admin)


@router.post("/admin/grant", response_model=AdminCreditGrantResponse)
async def grant_credits_under_credits(
    session: SessionDep,
    payload: AdminCreditGrantRequest,
    admin: User = Depends(require_admin),
):
    return await _grant_bonus_credits_for_admin(session, payload, admin)


@admin_router.post("/credits/grant", response_model=AdminCreditGrantResponse)
async def grant_credits_root(
    session: SessionDep,
    payload: AdminCreditGrantRequest,
    admin: User = Depends(require_admin),
):
    return await _grant_bonus_credits_for_admin(session, payload, admin)


@router.post("/admin/deduct", response_model=AdminCreditDeductResponse)
async def deduct_credits_under_credits(
    session: SessionDep,
    payload: AdminCreditDeductRequest,
    admin: User = Depends(require_admin),
):
    return await _deduct_bonus_credits_for_admin(session, payload, admin)


@admin_router.post("/credits/deduct", response_model=AdminCreditDeductResponse)
async def deduct_credits_root(
    session: SessionDep,
    payload: AdminCreditDeductRequest,
    admin: User = Depends(require_admin),
):
    return await _deduct_bonus_credits_for_admin(session, payload, admin)


@router.get("/admin/users/{user_id}/transactions", response_model=List[CreditTransactionOut])
@admin_router.get("/users/{user_id}/transactions", response_model=List[CreditTransactionOut])
async def get_user_transactions_for_admin(
    user_id: int,
    session: SessionDep,
    admin: User = Depends(require_admin),
):
    """Returns credit transaction history for a specific user to aid administrative review."""
    stmt = (
        select(CreditTransaction)
        .where(CreditTransaction.user_id == user_id)
        .order_by(desc(CreditTransaction.created_at))
        .limit(50)
    )
    return (await session.scalars(stmt)).all()


# Legacy backward-compatible endpoint
@router.post("/admin/recharge", response_model=WalletOut)
async def recharge_user_credits(
    session: SessionDep,
    payload: ManualCreditAdjustment,
    admin: User = Depends(require_admin),
):
    """
    Admin-only endpoint to recharge a user's credits.
    """
    if payload.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Credit recharge amount must be a positive integer.",
        )

    target_user = await session.scalar(select(User).where(User.id == payload.user_id))
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target user ID {payload.user_id} does not exist.",
        )

    wallet = await add_admin_credits(
        session=session,
        user_id=payload.user_id,
        amount=payload.amount,
        reason=payload.reason or f"ADMIN_RECHARGE_BY_{admin.id}",
        admin_id=admin.id,
        credit_type=payload.credit_type,
    )
    return WalletOut(
        credits_remaining=wallet.credits_remaining,
        daily_credits_remaining=wallet.daily_credits_remaining,
        bonus_credits_remaining=wallet.bonus_credits_remaining,
        daily_limit=5,
        last_reset_date=wallet.last_reset_date,
    )
