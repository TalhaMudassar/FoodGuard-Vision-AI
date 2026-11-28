"""
Credit-metered engine package for FoodGuard SaaS platform.
Handles 5 free daily scans, Asia/Karachi midnight reset, and row-level locked wallet transactions.
"""

from .models import UserWallet, CreditTransaction
from .schemas import WalletOut, CreditTransactionOut
from .services import (
    initialize_user_wallet,
    verify_and_deduct_credit,
    get_or_lazy_reset_wallet,
    reset_all_wallets_daily,
    refund_credit,
    add_admin_credits,
)
from .deps import get_current_user_with_credit
from .routers import router as credits_router

__all__ = [
    "UserWallet",
    "CreditTransaction",
    "WalletOut",
    "CreditTransactionOut",
    "initialize_user_wallet",
    "verify_and_deduct_credit",
    "get_or_lazy_reset_wallet",
    "reset_all_wallets_daily",
    "refund_credit",
    "add_admin_credits",
    "get_current_user_with_credit",
    "credits_router",
]
