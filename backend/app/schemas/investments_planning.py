"""Pydantic schemas for investments, budgets, and financial goals."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional
from pydantic import BaseModel, Field


ASSET_TYPES = Literal[
    "stocks",
    "mutual_funds",
    "etfs",
    "fixed_deposits",
    "recurring_deposits",
    "bonds",
    "gold",
    "other",
]
VALUATION_SOURCES = Literal["manual", "imported", "external_api"]


class InvestmentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    symbol: Optional[str] = Field(default=None, max_length=30)
    asset_type: ASSET_TYPES
    quantity: Decimal = Field(..., gt=Decimal("0"))
    average_buy_price: Decimal = Field(..., gt=Decimal("0"))
    current_unit_price: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    currency: str = Field(default="USD", min_length=3, max_length=3)
    valuation_source: VALUATION_SOURCES = "manual"
    account_id: Optional[str] = None
    organization_id: Optional[str] = None
    purchase_date: Optional[date] = None
    maturity_date: Optional[date] = None
    interest_rate: Optional[Decimal] = Field(default=None, ge=Decimal("0"), le=Decimal("100"))
    notes: Optional[str] = None


class InvestmentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    symbol: Optional[str] = Field(default=None, max_length=30)
    current_unit_price: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    valuation_source: Optional[VALUATION_SOURCES] = None
    maturity_date: Optional[date] = None
    interest_rate: Optional[Decimal] = Field(default=None, ge=Decimal("0"), le=Decimal("100"))
    notes: Optional[str] = None


class InvestmentTradeRequest(BaseModel):
    action: Literal["buy", "sell", "dividend"]
    quantity: Decimal = Field(..., gt=Decimal("0"))
    unit_price: Decimal = Field(..., gt=Decimal("0"))
    fees: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))
    transaction_date: date
    valuation_source: VALUATION_SOURCES = "manual"
    notes: Optional[str] = None


class InvestmentTransactionResponse(BaseModel):
    id: str
    investment_id: str
    action: str
    quantity: Decimal
    unit_price: Decimal
    total_amount: Decimal
    fees: Decimal
    realized_pnl: Decimal
    transaction_date: date
    valuation_source: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class InvestmentResponse(BaseModel):
    id: str
    user_id: str
    organization_id: Optional[str] = None
    name: str
    symbol: Optional[str] = None
    asset_type: str
    quantity: Decimal
    average_buy_price: Decimal
    invested_amount: Decimal
    current_unit_price: Decimal
    current_valuation: Decimal
    realized_gain: Decimal
    unrealized_gain: Decimal
    unrealized_return_pct: Decimal
    currency: str
    valuation_source: str
    valuation_updated_at: Optional[datetime] = None
    purchase_date: Optional[date] = None
    maturity_date: Optional[date] = None
    interest_rate: Optional[Decimal] = None
    notes: Optional[str] = None
    created_at: datetime


class PortfolioAllocationItem(BaseModel):
    asset_type: str
    invested_amount: Decimal
    current_valuation: Decimal
    allocation_pct: Decimal
    unrealized_gain: Decimal
    realized_gain: Decimal


class PortfolioSummaryResponse(BaseModel):
    total_invested: Decimal
    total_current_valuation: Decimal
    total_unrealized_gain: Decimal
    total_realized_gain: Decimal
    overall_return_pct: Decimal
    holdings_count: int
    allocation: List[PortfolioAllocationItem]
    valuation_sources_breakdown: dict[str, int]


class BudgetCategoryInput(BaseModel):
    category_name: str = Field(..., min_length=1, max_length=80)
    allocated_amount: Decimal = Field(..., gt=Decimal("0"))
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)


class BudgetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    period_type: Literal["monthly", "annual", "custom"] = "monthly"
    start_date: date
    end_date: date
    total_limit: Decimal = Field(..., gt=Decimal("0"))
    alert_threshold_pct: int = Field(default=80, ge=1, le=100)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    organization_id: Optional[str] = None
    notes: Optional[str] = None
    categories: List[BudgetCategoryInput] = []


class BudgetUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    total_limit: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    alert_threshold_pct: Optional[int] = Field(default=None, ge=1, le=100)
    is_active: Optional[bool] = None
    notes: Optional[str] = None
    categories: Optional[List[BudgetCategoryInput]] = None


class BudgetCategoryStatus(BaseModel):
    category_name: str
    allocated_amount: Decimal
    actual_spent: Decimal
    remaining_amount: Decimal
    utilization_pct: Decimal
    is_overspent: bool
    alert_triggered: bool


class BudgetStatusResponse(BaseModel):
    id: str
    name: str
    period_type: str
    start_date: date
    end_date: date
    total_limit: Decimal
    actual_spent: Decimal
    remaining_amount: Decimal
    utilization_pct: Decimal
    alert_threshold_pct: int
    is_overspent: bool
    alert_triggered: bool
    currency: str
    is_active: bool
    notes: Optional[str] = None
    categories: List[BudgetCategoryStatus] = []
    created_at: datetime


class FinancialGoalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    goal_type: Literal[
        "emergency_fund",
        "vehicle_purchase",
        "home_purchase",
        "education_savings",
        "general_savings",
        "retirement",
    ] = "general_savings"
    target_amount: Decimal = Field(..., gt=Decimal("0"))
    current_amount: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"))
    currency: str = Field(default="USD", min_length=3, max_length=3)
    target_date: date
    priority: Literal["low", "medium", "high"] = "medium"
    organization_id: Optional[str] = None
    notes: Optional[str] = None


class FinancialGoalUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    target_amount: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    target_date: Optional[date] = None
    status: Optional[Literal["active", "completed", "paused", "cancelled"]] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    notes: Optional[str] = None


class GoalContributionCreate(BaseModel):
    amount: Decimal = Field(..., gt=Decimal("0"))
    contribution_date: date
    notes: Optional[str] = None


class GoalContributionResponse(BaseModel):
    id: str
    goal_id: str
    amount: Decimal
    contribution_date: date
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class FinancialGoalResponse(BaseModel):
    id: str
    user_id: str
    name: str
    goal_type: str
    target_amount: Decimal
    current_amount: Decimal
    remaining_amount: Decimal
    completion_pct: Decimal
    monthly_required: Decimal
    currency: str
    target_date: date
    status: str
    priority: str
    notes: Optional[str] = None
    created_at: datetime
