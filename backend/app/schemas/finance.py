"""Pydantic schemas for accounts, organizations, categories, transactions, and recurring rules."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class FinancialAccountCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    account_type: Literal["checking", "savings", "credit_card", "cash", "investment", "business"] = "checking"
    institution_name: Optional[str] = Field(default=None, max_length=120)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    initial_balance: Decimal = Field(default=Decimal("0.00"))
    organization_id: Optional[str] = None

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, v: str) -> str:
        return v.upper()


class FinancialAccountUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    account_type: Optional[Literal["checking", "savings", "credit_card", "cash", "investment", "business"]] = None
    institution_name: Optional[str] = Field(default=None, max_length=120)
    is_active: Optional[bool] = None


class FinancialAccountResponse(BaseModel):
    id: str
    user_id: str
    organization_id: Optional[str] = None
    name: str
    account_type: str
    institution_name: Optional[str] = None
    currency: str
    initial_balance: Decimal
    current_balance: Decimal
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    description: Optional[str] = Field(default=None, max_length=255)
    color: str = Field(default="#64748b", max_length=20)
    icon: str = Field(default="tag", max_length=40)


class CategoryResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    name: str
    slug: str
    description: Optional[str] = None
    color: str
    icon: str
    is_system: bool

    model_config = {"from_attributes": True}


class TransactionCreate(BaseModel):
    transaction_type: Literal["expense", "income", "transfer"]
    category_name: str = Field(..., min_length=1, max_length=80)
    title: str = Field(..., min_length=1, max_length=180)
    amount: Decimal = Field(..., gt=Decimal("0"))
    currency: str = Field(default="USD", min_length=3, max_length=3)
    transaction_date: date
    payment_method: Literal[
        "cash", "debit_card", "credit_card", "bank_transfer", "upi", "check", "other"
    ] = "bank_transfer"
    account_id: Optional[str] = None
    organization_id: Optional[str] = None
    merchant_or_source: Optional[str] = Field(default=None, max_length=150)
    notes: Optional[str] = None
    is_recurring: bool = False
    tags: Optional[str] = Field(default=None, max_length=255)

    @field_validator("currency")
    @classmethod
    def upper_currency(cls, v: str) -> str:
        return v.upper()


class TransactionUpdate(BaseModel):
    transaction_type: Optional[Literal["expense", "income", "transfer"]] = None
    category_name: Optional[str] = Field(default=None, min_length=1, max_length=80)
    title: Optional[str] = Field(default=None, min_length=1, max_length=180)
    amount: Optional[Decimal] = Field(default=None, gt=Decimal("0"))
    currency: Optional[str] = Field(default=None, min_length=3, max_length=3)
    transaction_date: Optional[date] = None
    payment_method: Optional[
        Literal["cash", "debit_card", "credit_card", "bank_transfer", "upi", "check", "other"]
    ] = None
    account_id: Optional[str] = None
    merchant_or_source: Optional[str] = Field(default=None, max_length=150)
    notes: Optional[str] = None
    tags: Optional[str] = Field(default=None, max_length=255)


class TransactionResponse(BaseModel):
    id: str
    user_id: str
    organization_id: Optional[str] = None
    account_id: Optional[str] = None
    transaction_type: str
    category_name: str
    title: str
    amount: Decimal
    currency: str
    transaction_date: date
    payment_method: str
    merchant_or_source: Optional[str] = None
    notes: Optional[str] = None
    attachment_name: Optional[str] = None
    attachment_path: Optional[str] = None
    is_recurring: bool
    tags: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TransactionListResponse(BaseModel):
    items: List[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class RecurringTransactionCreate(BaseModel):
    transaction_type: Literal["expense", "income"]
    category_name: str = Field(..., min_length=1, max_length=80)
    title: str = Field(..., min_length=1, max_length=180)
    amount: Decimal = Field(..., gt=Decimal("0"))
    currency: str = Field(default="USD", min_length=3, max_length=3)
    payment_method: Literal[
        "cash", "debit_card", "credit_card", "bank_transfer", "upi", "check", "other"
    ] = "bank_transfer"
    account_id: Optional[str] = None
    organization_id: Optional[str] = None
    frequency: Literal["daily", "weekly", "biweekly", "monthly", "quarterly", "yearly"] = "monthly"
    start_date: date
    end_date: Optional[date] = None
    notes: Optional[str] = None


class RecurringTransactionResponse(BaseModel):
    id: str
    user_id: str
    transaction_type: str
    category_name: str
    title: str
    amount: Decimal
    currency: str
    payment_method: str
    frequency: str
    start_date: date
    end_date: Optional[date] = None
    next_run_date: date
    is_active: bool
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class BulkImportResult(BaseModel):
    imported_count: int
    skipped_count: int
    errors: List[str] = []


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    description: Optional[str] = None
    default_currency: str = Field(default="USD", min_length=3, max_length=3)


class OrganizationMemberAdd(BaseModel):
    user_email: str
    org_role: Literal["financial_manager", "analyst", "member"] = "member"


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str] = None
    default_currency: str
    owner_id: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}
