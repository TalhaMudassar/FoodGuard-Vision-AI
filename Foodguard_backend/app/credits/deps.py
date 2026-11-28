"""
Credit guard dependencies for FastAPI routers.
"""

from typing import Tuple
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.config import SessionDep
from app.account.deps import get_current_user
from app.account.models import User
from .models import UserWallet
from .services import verify_and_deduct_credit, get_or_lazy_reset_wallet


async def get_current_user_with_credit(
    request: Request,
    session: SessionDep,
) -> Tuple[User, UserWallet]:
    """
    FastAPI dependency guard enforcing:
    1. Active user authentication.
    2. Row-level locked wallet verification (SELECT FOR UPDATE).
    3. Daily midnight PKT lazy reset.
    4. Exact HTTP 403 CREDIT_LIMIT_EXCEEDED when balance < 1.
    5. Deducts 1 credit on approval and logs audit record.
    """
    user = await get_current_user(session, request)
    wallet = await verify_and_deduct_credit(user.id, session)
    return user, wallet


async def get_user_wallet_readonly(
    request: Request,
    session: SessionDep,
) -> Tuple[User, UserWallet]:
    """
    Retrieves current user and their wallet with lazy midnight reset without deducting credit.
    """
    user = await get_current_user(session, request)
    wallet = await get_or_lazy_reset_wallet(user.id, session)
    return user, wallet
