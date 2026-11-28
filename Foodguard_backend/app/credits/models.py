from datetime import datetime, timezone, date
from typing import Optional, TYPE_CHECKING
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Integer, String, Date, DateTime, ForeignKey
from app.db.base import Base

if TYPE_CHECKING:
    from app.account.models import User


class UserWallet(Base):
    """
    User credit wallet with separated daily credits (5/day) and permanent bonus credits.
    Daily credits reset at 00:00 Asia/Karachi time.
    Bonus credits never expire and are consumed after daily credits.
    Legacy credits_remaining is maintained as daily_credits_remaining + bonus_credits_remaining.
    """
    __tablename__ = "user_wallets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False
    )
    credits_remaining: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    daily_credits_remaining: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    bonus_credits_remaining: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_reset_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    user: Mapped["User"] = relationship("User", lazy="selectin", foreign_keys=[user_id])

    def sync_total(self) -> int:
        """Keeps legacy credits_remaining field synchronized with daily + bonus."""
        self.credits_remaining = self.daily_credits_remaining + self.bonus_credits_remaining
        return self.credits_remaining

    def __repr__(self) -> str:
        return f"<UserWallet(id={self.id}, user_id={self.user_id}, daily={self.daily_credits_remaining}, bonus={self.bonus_credits_remaining}, total={self.credits_remaining}, reset={self.last_reset_date})>"


class CreditTransaction(Base):
    """
    Audit ledger tracking all credit operations:
    Deductions (-1 for prediction), grants (daily reset, admin bonus grant), and refunds.
    """
    __tablename__ = "credit_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    credit_type: Mapped[str] = mapped_column(String(20), default="DAILY", nullable=False)
    balance_after: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(String(100), nullable=False)
    admin_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped["User"] = relationship("User", lazy="selectin", foreign_keys=[user_id])
    admin: Mapped[Optional["User"]] = relationship("User", lazy="selectin", foreign_keys=[admin_id])

    def __repr__(self) -> str:
        return f"<CreditTransaction(id={self.id}, user_id={self.user_id}, amt={self.amount}, type={self.credit_type}, bal_after={self.balance_after}, reason='{self.reason}')>"
