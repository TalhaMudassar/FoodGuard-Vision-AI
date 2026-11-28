from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, Field
from .utils import SUPPORT_WHATSAPP, SUPPORT_EMAIL, DAILY_FREE_LIMIT, TIMEZONE_PKT


class WalletOut(BaseModel):
    credits_remaining: int = 5
    daily_credits_remaining: int = 5
    bonus_credits_remaining: int = 0
    daily_limit: int = DAILY_FREE_LIMIT
    last_reset_date: date
    reset_timezone: str = TIMEZONE_PKT
    support_whatsapp: str = SUPPORT_WHATSAPP
    support_email: str = SUPPORT_EMAIL

    model_config = {"from_attributes": True}


class CreditTransactionOut(BaseModel):
    id: int
    user_id: int
    amount: int
    credit_type: str = "DAILY"
    balance_after: Optional[int] = None
    reason: str
    admin_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class CreditLimitExceededDetail(BaseModel):
    error: str = "CREDIT_LIMIT_EXCEEDED"
    message: str = "You have reached your daily limit of 5 free searches."
    support_whatsapp: str = SUPPORT_WHATSAPP
    support_email: str = SUPPORT_EMAIL


class ManualCreditAdjustment(BaseModel):
    user_id: int
    amount: int = Field(..., gt=0, le=1000, description="Positive integer to grant credits")
    credit_type: str = Field(default="BONUS", description="Type of credit to grant: BONUS or DAILY")
    reason: str = Field(default="ADMIN_MANUAL_RECHARGE", min_length=3, max_length=200, description="Reason for adjustment")


class AdminRecentPrediction(BaseModel):
    id: int
    user_id: Optional[int] = None
    food_name: Optional[str] = None
    is_food: bool = True
    freshness: Optional[str] = None
    calories_per_100g: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminRecentTransaction(BaseModel):
    id: int
    user_id: int
    amount: int
    credit_type: str = "DAILY"
    balance_after: Optional[int] = None
    reason: str
    admin_id: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AdminDashboardStats(BaseModel):
    total_users: int
    verified_users: int
    unverified_users: int
    total_daily_credits: int
    total_bonus_credits: int
    total_credits: int
    recent_predictions: list[AdminRecentPrediction] = []
    recent_transactions: list[AdminRecentTransaction] = []


class AdminUserSearchResult(BaseModel):
    user_id: int
    email: str
    is_verified: bool
    is_active: bool
    is_admin: bool
    daily_credits_remaining: int
    bonus_credits_remaining: int
    credits_remaining: int
    last_reset_date: Optional[date] = None
    created_at: Optional[datetime] = None


class AdminCreditGrantRequest(BaseModel):
    user_id: int
    amount: int = Field(..., gt=0, le=1000, description="Positive bonus credits to grant")
    reason: str = Field(..., min_length=3, max_length=200, description="Audit reason for administrative grant")


class AdminCreditGrantResponse(BaseModel):
    success: bool = True
    message: str
    user_id: int
    amount_granted: int
    credit_type: str = "BONUS"
    daily_credits_remaining: int
    bonus_credits_remaining: int
    credits_remaining: int
    transaction_id: Optional[int] = None
    reason: str
    admin_id: int


class AdminCreditDeductRequest(BaseModel):
    user_id: int
    amount: int = Field(..., gt=0, le=1000, description="Positive bonus credits to deduct")
    reason: str = Field(..., min_length=3, max_length=200, description="Audit reason for administrative deduction")


class AdminCreditDeductResponse(BaseModel):
    success: bool = True
    message: str
    user_id: int
    amount_deducted: int
    credit_type: str = "BONUS"
    daily_credits_remaining: int
    bonus_credits_remaining: int
    credits_remaining: int
    transaction_id: Optional[int] = None
    reason: str
    admin_id: int

