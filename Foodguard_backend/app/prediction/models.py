"""
SQLAlchemy ORM models for prediction logs and scan history.
"""

from datetime import datetime, timezone
from typing import Optional, Any, TYPE_CHECKING
from sqlalchemy import Integer, String, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base

if TYPE_CHECKING:
    from app.account.models import User


class PredictionHistory(Base):
    """
    Tracks all AI food quality & price prediction scans performed by users.
    """
    __tablename__ = "prediction_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )
    image_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    food_name: Mapped[Optional[str]] = mapped_column(String(150), index=True, nullable=True)
    is_food: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    freshness: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    calories_per_100g: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    raw_analysis_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    matched_price_json: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", lazy="selectin")

    def __repr__(self) -> str:
        return f"<PredictionHistory(id={self.id}, user_id={self.user_id}, food='{self.food_name}', fresh='{self.freshness}')>"
