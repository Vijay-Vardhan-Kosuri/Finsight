"""Financial accounts, organizations, categories, transactions, and recurring endpoints."""

from datetime import date
from decimal import Decimal
import math
from typing import Optional
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import require_permissions
from app.models.auth import User
from app.models.finance import RecurringTransaction
from app.models.organization import Organization, OrganizationMembership
from app.schemas.finance import (
    BulkImportResult,
    CategoryCreate,
    CategoryResponse,
    FinancialAccountCreate,
    FinancialAccountResponse,
    FinancialAccountUpdate,
    OrganizationCreate,
    OrganizationMemberAdd,
    OrganizationResponse,
    RecurringTransactionCreate,
    RecurringTransactionResponse,
    TransactionCreate,
    TransactionListResponse,
    TransactionResponse,
    TransactionUpdate,
)
from app.services import finance_service

router = APIRouter(tags=["Transactions & Accounts"])


@router.get("/accounts", response_model=list[FinancialAccountResponse])
def list_accounts(
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("accounts:read")),
    db: Session = Depends(get_db),
):
    return finance_service.list_accounts(db, current_user, organization_id=organization_id)


@router.post("/accounts", response_model=FinancialAccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(
    payload: FinancialAccountCreate,
    current_user: User = Depends(require_permissions("accounts:manage")),
    db: Session = Depends(get_db),
):
    return finance_service.create_account(db, current_user, payload)


@router.put("/accounts/{account_id}", response_model=FinancialAccountResponse)
def update_account(
    account_id: str,
    payload: FinancialAccountUpdate,
    current_user: User = Depends(require_permissions("accounts:manage")),
    db: Session = Depends(get_db),
):
    return finance_service.update_account(db, current_user, account_id, payload)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    account_id: str,
    current_user: User = Depends(require_permissions("accounts:manage")),
    db: Session = Depends(get_db),
):
    finance_service.delete_account(db, current_user, account_id)


@router.get("/categories/expense", response_model=list[CategoryResponse])
def list_expense_categories(
    current_user: User = Depends(require_permissions("transactions:read")),
    db: Session = Depends(get_db),
):
    return finance_service.list_categories(db, current_user, "expense")


@router.post("/categories/expense", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_expense_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_permissions("expenses:manage")),
    db: Session = Depends(get_db),
):
    return finance_service.create_category(db, current_user, "expense", payload)


@router.get("/categories/income", response_model=list[CategoryResponse])
def list_income_categories(
    current_user: User = Depends(require_permissions("transactions:read")),
    db: Session = Depends(get_db),
):
    return finance_service.list_categories(db, current_user, "income")


@router.post("/categories/income", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_income_category(
    payload: CategoryCreate,
    current_user: User = Depends(require_permissions("income:manage")),
    db: Session = Depends(get_db),
):
    return finance_service.create_category(db, current_user, "income", payload)


@router.get("/transactions", response_model=TransactionListResponse)
def list_transactions(
    transaction_type: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    payment_method: Optional[str] = Query(default=None),
    account_id: Optional[str] = Query(default=None),
    organization_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    min_amount: Optional[Decimal] = Query(default=None),
    max_amount: Optional[Decimal] = Query(default=None),
    sort_by: str = Query(default="transaction_date"),
    sort_order: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    current_user: User = Depends(require_permissions("transactions:read")),
    db: Session = Depends(get_db),
):
    items, total = finance_service.list_transactions(
        db,
        current_user,
        transaction_type=transaction_type,
        category=category,
        payment_method=payment_method,
        account_id=account_id,
        organization_id=organization_id,
        search=search,
        start_date=start_date,
        end_date=end_date,
        min_amount=min_amount,
        max_amount=max_amount,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, math.ceil(total / page_size))
    return TransactionListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/transactions", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    return finance_service.create_transaction(db, current_user, payload)


@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: str,
    current_user: User = Depends(require_permissions("transactions:read")),
    db: Session = Depends(get_db),
):
    return finance_service.get_transaction(db, current_user, transaction_id)


@router.put("/transactions/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: str,
    payload: TransactionUpdate,
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    return finance_service.update_transaction(db, current_user, transaction_id, payload)


@router.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: str,
    current_user: User = Depends(require_permissions("transactions:delete")),
    db: Session = Depends(get_db),
):
    finance_service.delete_transaction(db, current_user, transaction_id)


@router.post("/transactions/{transaction_id}/attachment", response_model=TransactionResponse)
async def upload_attachment(
    transaction_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    return await finance_service.save_transaction_attachment(db, current_user, transaction_id, file)


@router.post("/transactions/bulk-import", response_model=BulkImportResult)
async def bulk_import_csv(
    file: UploadFile = File(...),
    account_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    text = raw.decode("utf-8-sig", errors="replace")
    return finance_service.bulk_import_transactions_csv(db, current_user, text, account_id=account_id)


@router.get("/recurring", response_model=list[RecurringTransactionResponse])
def list_recurring_rules(
    current_user: User = Depends(require_permissions("transactions:read")),
    db: Session = Depends(get_db),
):
    return (
        db.query(RecurringTransaction)
        .filter(RecurringTransaction.user_id == current_user.id, RecurringTransaction.is_deleted.is_(False))
        .order_by(RecurringTransaction.next_run_date.asc())
        .all()
    )


@router.post("/recurring", response_model=RecurringTransactionResponse, status_code=status.HTTP_201_CREATED)
def create_recurring_rule(
    payload: RecurringTransactionCreate,
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    return finance_service.create_recurring_rule(db, current_user, payload)


@router.post("/recurring/{rule_id}/execute", response_model=TransactionResponse)
def trigger_recurring_rule(
    rule_id: str,
    current_user: User = Depends(require_permissions("transactions:write")),
    db: Session = Depends(get_db),
):
    return finance_service.execute_recurring_rule(db, current_user, rule_id)


@router.get("/organizations", response_model=list[OrganizationResponse])
def list_organizations(
    current_user: User = Depends(require_permissions("organizations:read")),
    db: Session = Depends(get_db),
):
    org_ids = [
        m.organization_id
        for m in db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id, OrganizationMembership.is_active.is_(True))
        .all()
    ]
    return (
        db.query(Organization)
        .filter(
            Organization.is_deleted.is_(False),
            (Organization.owner_id == current_user.id) | (Organization.id.in_(org_ids)),
        )
        .all()
    )


@router.post("/organizations", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(require_permissions("organizations:manage")),
    db: Session = Depends(get_db),
):
    return finance_service.create_organization(db, current_user, payload)


@router.post("/organizations/{org_id}/members")
def add_organization_member(
    org_id: str,
    payload: OrganizationMemberAdd,
    current_user: User = Depends(require_permissions("organizations:manage")),
    db: Session = Depends(get_db),
):
    membership = finance_service.add_organization_member(db, current_user, org_id, payload)
    return {"id": membership.id, "organization_id": membership.organization_id, "org_role": membership.org_role}
