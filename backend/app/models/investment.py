"""Investment portfolio and transaction models."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import Date, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import SoftDeleteMixin, TimestampMixin, UUIDMixin


class Investment(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Tracked investment holding with explicit valuation data-source attribution."""

    __tablename__ = "investments"
    __table_args__ = (
        Index("ix_investments_user_asset_type", "user_id", "asset_type"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    account_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("financial_accounts.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    symbol: Mapped[Optional[str]] = mapped_column(String(30), nullable=True, index=True)
    asset_type: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True
    )  # stocks, mutual_funds, etfs, fixed_deposits, recurring_deposits, bonds, gold, other
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), default=Decimal("0.000000"), nullable=False
    )
    average_buy_price: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    invested_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    current_unit_price: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    current_valuation: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    realized_gain: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    valuation_source: Mapped[str] = mapped_column(
        String(30), default="manual", nullable=False
    )  # manual, imported, external_api
    valuation_updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    purchase_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    maturity_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    interest_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(7, 4), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    transactions: Mapped[List["InvestmentTransaction"]] = relationship(
        "InvestmentTransaction", back_populates="investment", cascade="all, delete-orphan"
    )


class InvestmentTransaction(Base, UUIDMixin, TimestampMixin):
    """Buy, sell, dividend, or valuation snapshot event for an investment."""

    __tablename__ = "investment_transactions"
    __table_args__ = (
        Index("ix_inv_tx_investment_date", "investment_id", "transaction_date"),
    )

    investment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("investments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action: Mapped[str] = mapped_column(
        String(20), nullable=False
    )  # buy, sell, dividend, valuation_update
    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), default=Decimal("0.000000"), nullable=False
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    fees: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    realized_pnl: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    valuation_source: Mapped[str] = mapped_column(String(30), default="manual", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    investment: Mapped["Investment"] = relationship("Investment", back_populates="transactions")
