"""Budget and financial goal models."""

from datetime import date
from decimal import Decimal
from typing import List, Optional
from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import SoftDeleteMixin, TimestampMixin, UUIDMixin


class Budget(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Monthly or annual budget plan."""

    __tablename__ = "budgets"
    __table_args__ = (
        Index("ix_budgets_user_period", "user_id", "period_type", "start_date"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    period_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="monthly"
    )  # monthly, annual, custom
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    total_limit: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    alert_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    categories: Mapped[List["BudgetCategory"]] = relationship(
        "BudgetCategory", back_populates="budget", cascade="all, delete-orphan"
    )


class BudgetCategory(Base, UUIDMixin, TimestampMixin):
    """Category-level allocation inside a budget."""

    __tablename__ = "budget_categories"
    __table_args__ = (
        UniqueConstraint("budget_id", "category_name", name="uq_budget_category_name"),
    )

    budget_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("budgets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    expense_category_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("expense_categories.id", ondelete="SET NULL"), nullable=True
    )
    category_name: Mapped[str] = mapped_column(String(80), nullable=False)
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    alert_threshold_pct: Mapped[int] = mapped_column(Integer, default=80, nullable=False)

    budget: Mapped["Budget"] = relationship("Budget", back_populates="categories")


class FinancialGoal(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    """Savings or financial milestone goal."""

    __tablename__ = "financial_goals"
    __table_args__ = (
        Index("ix_financial_goals_user_status", "user_id", "status"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    goal_type: Mapped[str] = mapped_column(
        String(50), default="general_savings", nullable=False
    )  # emergency_fund, vehicle_purchase, home_purchase, education_savings, general_savings, retirement
    target_amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    current_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), default=Decimal("0.0000"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    target_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )  # active, completed, paused, cancelled
    priority: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    contributions: Mapped[List["GoalContribution"]] = relationship(
        "GoalContribution", back_populates="goal", cascade="all, delete-orphan"
    )


class GoalContribution(Base, UUIDMixin, TimestampMixin):
    """Individual contribution recorded toward a financial goal."""

    __tablename__ = "goal_contributions"
    __table_args__ = (
        Index("ix_goal_contributions_goal_date", "goal_id", "contribution_date"),
    )

    goal_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("financial_goals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    contribution_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    goal: Mapped["FinancialGoal"] = relationship("FinancialGoal", back_populates="contributions")
