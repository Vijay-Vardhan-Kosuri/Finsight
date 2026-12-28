"""Core financial accounts, categories, transactions, and recurring schedules."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import SoftDeleteMixin, TimestampMixin, UUIDMixin


class FinancialAccount(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Bank, cash, credit card, or business financial account."""

    __tablename__ = "financial_accounts"
    __table_args__ = (
        Index("ix_financial_accounts_user_org", "user_id", "organization_id"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_type: Mapped[str] = mapped_column(
        String(40), nullable=False, default="checking"
    )  # checking, savings, credit_card, cash, investment, business
    institution_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    initial_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="financial_accounts")
    organization: Mapped[Optional["Organization"]] = relationship(
        "Organization", back_populates="financial_accounts"
    )
    transactions: Mapped[List["Transaction"]] = relationship(
        "Transaction", back_populates="account"
    )


class ExpenseCategory(Base, UUIDMixin, TimestampMixin):
    """Expense category taxonomy."""

    __tablename__ = "expense_categories"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_expense_category_user_name"),
    )

    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    color: Mapped[str] = mapped_column(String(20), default="#64748b", nullable=False)
    icon: Mapped[str] = mapped_column(String(40), default="tag", nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class IncomeCategory(Base, UUIDMixin, TimestampMixin):
    """Income category taxonomy."""

    __tablename__ = "income_categories"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_income_category_user_name"),
    )

    user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    color: Mapped[str] = mapped_column(String(20), default="#10b981", nullable=False)
    icon: Mapped[str] = mapped_column(String(40), default="wallet", nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Transaction(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Normalized financial transaction (income, expense, or transfer)."""

    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_user_date", "user_id", "transaction_date"),
        Index("ix_transactions_type_date", "transaction_type", "transaction_date"),
        Index("ix_transactions_org_date", "organization_id", "transaction_date"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    account_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("financial_accounts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    transaction_type: Mapped[str] = mapped_column(
        String(20), nullable=False, index=True
    )  # expense, income, transfer
    expense_category_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("expense_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    income_category_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("income_categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category_name: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    transaction_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payment_method: Mapped[str] = mapped_column(
        String(40), default="bank_transfer", nullable=False
    )  # cash, debit_card, credit_card, bank_transfer, upi, check, other
    merchant_or_source: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attachment_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    attachment_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recurring_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("recurring_transactions.id", ondelete="SET NULL"), nullable=True
    )
    tags: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    account: Mapped[Optional["FinancialAccount"]] = relationship(
        "FinancialAccount", back_populates="transactions"
    )
    expense_category: Mapped[Optional["ExpenseCategory"]] = relationship("ExpenseCategory")
    income_category: Mapped[Optional["IncomeCategory"]] = relationship("IncomeCategory")


class RecurringTransaction(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Recurring income or expense template."""

    __tablename__ = "recurring_transactions"
    __table_args__ = (
        Index("ix_recurring_user_next_run", "user_id", "next_run_date"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    account_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("financial_accounts.id", ondelete="SET NULL"), nullable=True
    )
    transaction_type: Mapped[str] = mapped_column(String(20), nullable=False)
    category_name: Mapped[str] = mapped_column(String(80), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    payment_method: Mapped[str] = mapped_column(String(40), default="bank_transfer", nullable=False)
    frequency: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monthly"
    )  # daily, weekly, biweekly, monthly, quarterly, yearly
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    next_run_date: Mapped[date] = mapped_column(Date, nullable=False)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
