"""
SQLAlchemy ORM models for AMIS (amis.pk) and PSBA (Sahulat Bazaar).
Decoupled schema architecture to accommodate different category hierarchies,
units, and fallback data structures.
Configured with async-friendly lazy="selectin" to prevent MissingGreenlet errors.
"""

from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import (
    String,
    Integer,
    Float,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Text,
    UniqueConstraint,
    Index,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


# ==============================================================================
# AMIS Models (amis.pk)
# ==============================================================================

class AmisDistrict(Base):
    """Administrative District in Punjab tracked by AMIS."""
    __tablename__ = "amis_districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    tehsils: Mapped[List["AmisTehsil"]] = relationship(
        "AmisTehsil",
        back_populates="district",
        cascade="all, delete-orphan",
        order_by="AmisTehsil.name",
        lazy="selectin"
    )
    price_records: Mapped[List["AmisPriceRecord"]] = relationship(
        "AmisPriceRecord",
        back_populates="district",
        cascade="all, delete-orphan",
        lazy="select"
    )

    def __repr__(self) -> str:
        return f"<AmisDistrict(id={self.id}, name='{self.name}')>"


class AmisTehsil(Base):
    """Tehsil or Market City under a District with verified amis.pk commodityId parameter."""
    __tablename__ = "amis_tehsils"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("amis_districts.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    commodity_id_param: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    source_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_district_headquarter: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    district: Mapped["AmisDistrict"] = relationship("AmisDistrict", back_populates="tehsils", lazy="selectin")
    price_records: Mapped[List["AmisPriceRecord"]] = relationship(
        "AmisPriceRecord",
        back_populates="tehsil",
        cascade="all, delete-orphan",
        lazy="select"
    )

    __table_args__ = (
        UniqueConstraint("district_id", "name", name="uq_amis_tehsil_district_name"),
    )

    def __repr__(self) -> str:
        return f"<AmisTehsil(id={self.id}, name='{self.name}', param={self.commodity_id_param})>"


class AmisCommodity(Base):
    """Canonical Agricultural Commodity tracked on amis.pk (136 total items)."""
    __tablename__ = "amis_commodities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, index=True)  # Grains, Vegetables, Fruits
    unit: Mapped[str] = mapped_column(String(50), default="Kg / 100Kg", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    price_records: Mapped[List["AmisPriceRecord"]] = relationship(
        "AmisPriceRecord",
        back_populates="commodity",
        lazy="select"
    )

    def __repr__(self) -> str:
        return f"<AmisCommodity(id={self.id}, name='{self.name}', category='{self.category}')>"


class AmisPriceRecord(Base):
    """
    Commodity price records for Tehsils and Districts.
    Includes bidirectional inheritance tracking flags.
    """
    __tablename__ = "amis_price_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("amis_districts.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    tehsil_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("amis_tehsils.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    commodity_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("amis_commodities.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    min_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    modal_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    price_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    is_inherited: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    inheritance_source: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )  # "DISTRICT_TO_TEHSIL" or "TEHSIL_TO_DISTRICT"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    district: Mapped["AmisDistrict"] = relationship("AmisDistrict", back_populates="price_records", lazy="selectin")
    tehsil: Mapped[Optional["AmisTehsil"]] = relationship("AmisTehsil", back_populates="price_records", lazy="selectin")
    commodity: Mapped["AmisCommodity"] = relationship("AmisCommodity", back_populates="price_records", lazy="selectin")

    __table_args__ = (
        Index("ix_amis_price_lookup", "district_id", "tehsil_id", "commodity_id", "price_date"),
        Index("ix_amis_district_date", "district_id", "price_date"),
        Index("ix_amis_tehsil_date", "tehsil_id", "price_date"),
    )

    def __repr__(self) -> str:
        return f"<AmisPriceRecord(id={self.id}, dist={self.district_id}, tehsil={self.tehsil_id}, comm={self.commodity_id}, modal={self.modal_price})>"


# ==============================================================================
# PSBA Models (Sahulat Bazaar)
# ==============================================================================

class PsbaCity(Base):
    """City or District with Sahulat Bazaar daily rate coverage."""
    __tablename__ = "psba_cities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    psba_district_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    price_records: Mapped[List["PsbaPriceRecord"]] = relationship(
        "PsbaPriceRecord",
        back_populates="city",
        cascade="all, delete-orphan",
        order_by="PsbaPriceRecord.price_date.desc()",
        lazy="select"
    )

    def __repr__(self) -> str:
        return f"<PsbaCity(id={self.id}, name='{self.name}')>"


class PsbaCommodity(Base):
    """Sahulat Bazaar commodity item."""
    __tablename__ = "psba_commodities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(150), unique=True, index=True, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        index=True
    )  # Vegetables, Fruits, Grains, Meat & Eggs, Pulses
    unit: Mapped[str] = mapped_column(String(50), default="kg", nullable=False)
    image_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    price_records: Mapped[List["PsbaPriceRecord"]] = relationship(
        "PsbaPriceRecord",
        back_populates="commodity",
        lazy="select"
    )

    def __repr__(self) -> str:
        return f"<PsbaCommodity(id={self.id}, name='{self.name}', category='{self.category}')>"


class PsbaPriceRecord(Base):
    """Daily price recorded at Sahulat Bazaars for a specific city and commodity."""
    __tablename__ = "psba_price_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    city_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("psba_cities.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    commodity_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("psba_commodities.id", ondelete="CASCADE"),
        index=True,
        nullable=False
    )
    price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Sahulat Bazaar subsidized price
    market_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Open market / DC price
    price_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # Relationships
    city: Mapped["PsbaCity"] = relationship("PsbaCity", back_populates="price_records", lazy="selectin")
    commodity: Mapped["PsbaCommodity"] = relationship("PsbaCommodity", back_populates="price_records", lazy="selectin")

    __table_args__ = (
        Index("ix_psba_price_lookup", "city_id", "commodity_id", "price_date"),
        Index("ix_psba_city_date", "city_id", "price_date"),
    )

    def __repr__(self) -> str:
        return f"<PsbaPriceRecord(id={self.id}, city={self.city_id}, comm={self.commodity_id}, price={self.price})>"


# ==============================================================================
# Unified Scraped Market Prices Model (Section 2.2)
# ==============================================================================

class MarketPrice(Base):
    """
    Unified indexed table of scraped Punjab commodity prices across AMIS and PSBA.
    Optimized for fast geographical and semantic commodity lookups.
    """
    __tablename__ = "market_prices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    commodity_name: Mapped[str] = mapped_column(String(150), index=True, nullable=False)
    source: Mapped[str] = mapped_column(String(20), index=True, nullable=False)  # "PSBA" or "AMIS"
    district: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    tehsil: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    min_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fixed_or_modal_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unit: Mapped[str] = mapped_column(String(50), default="1 Kg", nullable=False)
    price_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("ix_market_prices_lookup", "commodity_name", "district", "tehsil", "price_date"),
        Index("ix_market_prices_district_date", "district", "price_date"),
        Index("ix_market_prices_source_date", "source", "price_date"),
    )

    def __repr__(self) -> str:
        return f"<MarketPrice(id={self.id}, comm='{self.commodity_name}', src='{self.source}', dist='{self.district}', teh='{self.tehsil}', price={self.fixed_or_modal_price})>"

