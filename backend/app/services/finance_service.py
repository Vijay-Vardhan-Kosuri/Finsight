"""Service layer for financial accounts, categories, transactions, recurring rules, and organizations."""

import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import io
import os
import re
from typing import List, Optional, Tuple
import uuid
from fastapi import UploadFile
from sqlalchemy import asc, desc
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.rbac import record_audit_log, verify_resource_access
from app.models.auth import User
from app.models.finance import (
    ExpenseCategory,
    FinancialAccount,
    IncomeCategory,
    RecurringTransaction,
    Transaction,
)
from app.models.organization import Organization, OrganizationMembership
from app.schemas.finance import (
    BulkImportResult,
    CategoryCreate,
    FinancialAccountCreate,
    FinancialAccountUpdate,
    OrganizationCreate,
    OrganizationMemberAdd,
    RecurringTransactionCreate,
    TransactionCreate,
    TransactionUpdate,
)

settings = get_settings()
ALLOWED_ATTACHMENT_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".csv", ".txt"}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower().strip()).strip("-")
    return slug or f"item-{uuid.uuid4().hex[:6]}"


def _apply_account_delta(db: Session, account_id: Optional[str], tx_type: str, amount: Decimal, reverse: bool = False) -> None:
    """Atomically adjust account current_balance for income/expense changes."""
    if not account_id:
        return
    account = db.query(FinancialAccount).filter(FinancialAccount.id == account_id).first()
    if not account:
        return
    sign = Decimal("1") if tx_type == "income" else Decimal("-1")
    if reverse:
        sign *= Decimal("-1")
    account.current_balance = (account.current_balance or Decimal("0")) + (sign * amount)


def list_accounts(db: Session, user: User, organization_id: Optional[str] = None) -> List[FinancialAccount]:
    """List financial accounts owned by user or belonging to specified organization."""
    query = db.query(FinancialAccount).filter(FinancialAccount.is_deleted.is_(False))
    if organization_id:
        query = query.filter(FinancialAccount.organization_id == organization_id)
    else:
        query = query.filter(FinancialAccount.user_id == user.id)
    return query.order_by(FinancialAccount.created_at.desc()).all()


def create_account(db: Session, user: User, payload: FinancialAccountCreate) -> FinancialAccount:
    """Create a new financial account."""
    account = FinancialAccount(
        user_id=user.id,
        organization_id=payload.organization_id,
        name=payload.name.strip(),
        account_type=payload.account_type,
        institution_name=payload.institution_name,
        currency=payload.currency.upper(),
        initial_balance=payload.initial_balance,
        current_balance=payload.initial_balance,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    record_audit_log(
        db, actor_user=user, action="account.create", resource_type="financial_account", resource_id=account.id
    )
    return account


def update_account(db: Session, user: User, account_id: str, payload: FinancialAccountUpdate) -> FinancialAccount:
    """Update an existing financial account."""
    account = (
        db.query(FinancialAccount)
        .filter(FinancialAccount.id == account_id, FinancialAccount.is_deleted.is_(False))
        .first()
    )
    if not account:
        raise NotFoundError("Financial account", account_id)
    verify_resource_access(db, user, account.user_id, account.organization_id, require_write=True)

    if payload.name is not None:
        account.name = payload.name.strip()
    if payload.account_type is not None:
        account.account_type = payload.account_type
    if payload.institution_name is not None:
        account.institution_name = payload.institution_name
    if payload.is_active is not None:
        account.is_active = payload.is_active
    db.commit()
    db.refresh(account)
    return account


def delete_account(db: Session, user: User, account_id: str) -> None:
    """Soft-delete a financial account."""
    account = (
        db.query(FinancialAccount)
        .filter(FinancialAccount.id == account_id, FinancialAccount.is_deleted.is_(False))
        .first()
    )
    if not account:
        raise NotFoundError("Financial account", account_id)
    verify_resource_access(db, user, account.user_id, account.organization_id, require_write=True)
    account.is_deleted = True
    account.deleted_at = datetime.now(timezone.utc)
    account.is_active = False
    db.commit()


def list_categories(db: Session, user: User, kind: str) -> list:
    """List system + user-defined categories for expenses or income."""
    model = ExpenseCategory if kind == "expense" else IncomeCategory
    return (
        db.query(model)
        .filter((model.user_id.is_(None)) | (model.user_id == user.id))
        .order_by(model.is_system.desc(), model.name.asc())
        .all()
    )


def create_category(db: Session, user: User, kind: str, payload: CategoryCreate):
    """Create a custom expense or income category."""
    model = ExpenseCategory if kind == "expense" else IncomeCategory
    existing = (
        db.query(model)
        .filter(model.user_id == user.id, model.name == payload.name.strip())
        .first()
    )
    if existing:
        raise ConflictError(f"Category '{payload.name}' already exists")
    cat = model(
        user_id=user.id,
        name=payload.name.strip(),
        slug=_slugify(payload.name),
        description=payload.description,
        color=payload.color,
        icon=payload.icon,
        is_system=False,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


def create_transaction(db: Session, user: User, payload: TransactionCreate) -> Transaction:
    """Create an income, expense, or transfer transaction and update account balance."""
    if payload.account_id:
        acct = (
            db.query(FinancialAccount)
            .filter(FinancialAccount.id == payload.account_id, FinancialAccount.is_deleted.is_(False))
            .first()
        )
        if not acct:
            raise NotFoundError("Financial account", payload.account_id)
        verify_resource_access(db, user, acct.user_id, acct.organization_id, require_write=True)

    exp_cat_id = None
    inc_cat_id = None
    if payload.transaction_type == "expense":
        cat = (
            db.query(ExpenseCategory)
            .filter(
                (ExpenseCategory.user_id.is_(None)) | (ExpenseCategory.user_id == user.id),
                ExpenseCategory.name.ilike(payload.category_name.strip()),
            )
            .first()
        )
        if cat:
            exp_cat_id = cat.id
    elif payload.transaction_type == "income":
        cat = (
            db.query(IncomeCategory)
            .filter(
                (IncomeCategory.user_id.is_(None)) | (IncomeCategory.user_id == user.id),
                IncomeCategory.name.ilike(payload.category_name.strip()),
            )
            .first()
        )
        if cat:
            inc_cat_id = cat.id

    tx = Transaction(
        user_id=user.id,
        organization_id=payload.organization_id,
        account_id=payload.account_id,
        transaction_type=payload.transaction_type,
        expense_category_id=exp_cat_id,
        income_category_id=inc_cat_id,
        category_name=payload.category_name.strip(),
        title=payload.title.strip(),
        amount=payload.amount,
        currency=payload.currency.upper(),
        transaction_date=payload.transaction_date,
        payment_method=payload.payment_method,
        merchant_or_source=payload.merchant_or_source,
        notes=payload.notes,
        is_recurring=payload.is_recurring,
        tags=payload.tags,
    )
    db.add(tx)
    if payload.transaction_type in ("income", "expense"):
        _apply_account_delta(db, payload.account_id, payload.transaction_type, payload.amount)

    db.commit()
    db.refresh(tx)
    record_audit_log(
        db,
        actor_user=user,
        action=f"transaction.create.{payload.transaction_type}",
        resource_type="transaction",
        resource_id=tx.id,
        details=f"{tx.title} ({tx.amount} {tx.currency})",
    )
    return tx


def list_transactions(
    db: Session,
    user: User,
    *,
    transaction_type: Optional[str] = None,
    category: Optional[str] = None,
    payment_method: Optional[str] = None,
    account_id: Optional[str] = None,
    organization_id: Optional[str] = None,
    search: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    min_amount: Optional[Decimal] = None,
    max_amount: Optional[Decimal] = None,
    sort_by: str = "transaction_date",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> Tuple[List[Transaction], int]:
    """Filter, search, sort, and paginate transactions."""
    query = db.query(Transaction).filter(Transaction.is_deleted.is_(False))
    if organization_id:
        query = query.filter(Transaction.organization_id == organization_id)
    else:
        query = query.filter(Transaction.user_id == user.id)

    if transaction_type:
        query = query.filter(Transaction.transaction_type == transaction_type)
    if category:
        query = query.filter(Transaction.category_name.ilike(category.strip()))
    if payment_method:
        query = query.filter(Transaction.payment_method == payment_method)
    if account_id:
        query = query.filter(Transaction.account_id == account_id)
    if start_date:
        query = query.filter(Transaction.transaction_date >= start_date)
    if end_date:
        query = query.filter(Transaction.transaction_date <= end_date)
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            (Transaction.title.ilike(pattern))
            | (Transaction.category_name.ilike(pattern))
            | (Transaction.merchant_or_source.ilike(pattern))
            | (Transaction.notes.ilike(pattern))
        )

    sort_col_map = {
        "transaction_date": Transaction.transaction_date,
        "amount": Transaction.amount,
        "created_at": Transaction.created_at,
        "title": Transaction.title,
        "category_name": Transaction.category_name,
    }
    sort_col = sort_col_map.get(sort_by, Transaction.transaction_date)
    order_fn = asc if sort_order.lower() == "asc" else desc

    total = query.count()
    items = (
        query.order_by(order_fn(sort_col), desc(Transaction.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total


def get_transaction(db: Session, user: User, transaction_id: str) -> Transaction:
    """Retrieve a single transaction and verify ownership."""
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.is_deleted.is_(False))
        .first()
    )
    if not tx:
        raise NotFoundError("Transaction", transaction_id)
    verify_resource_access(db, user, tx.user_id, tx.organization_id, require_write=False)
    return tx


def update_transaction(
    db: Session, user: User, transaction_id: str, payload: TransactionUpdate
) -> Transaction:
    """Update a transaction and reconcile account balance."""
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.is_deleted.is_(False))
        .first()
    )
    if not tx:
        raise NotFoundError("Transaction", transaction_id)
    verify_resource_access(db, user, tx.user_id, tx.organization_id, require_write=True)

    # Reverse prior account impact
    if tx.transaction_type in ("income", "expense"):
        _apply_account_delta(db, tx.account_id, tx.transaction_type, tx.amount, reverse=True)

    for field in (
        "transaction_type",
        "category_name",
        "title",
        "amount",
        "currency",
        "transaction_date",
        "payment_method",
        "account_id",
        "merchant_or_source",
        "notes",
        "tags",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(tx, field, val.upper() if field == "currency" else val)

    if tx.transaction_type in ("income", "expense"):
        _apply_account_delta(db, tx.account_id, tx.transaction_type, tx.amount, reverse=False)

    db.commit()
    db.refresh(tx)
    record_audit_log(
        db, actor_user=user, action="transaction.update", resource_type="transaction", resource_id=tx.id
    )
    return tx


def delete_transaction(db: Session, user: User, transaction_id: str) -> None:
    """Soft-delete a transaction and reverse its balance impact."""
    tx = (
        db.query(Transaction)
        .filter(Transaction.id == transaction_id, Transaction.is_deleted.is_(False))
        .first()
    )
    if not tx:
        raise NotFoundError("Transaction", transaction_id)
    verify_resource_access(db, user, tx.user_id, tx.organization_id, require_write=True)

    if tx.transaction_type in ("income", "expense"):
        _apply_account_delta(db, tx.account_id, tx.transaction_type, tx.amount, reverse=True)

    tx.is_deleted = True
    tx.deleted_at = datetime.now(timezone.utc)
    db.commit()
    record_audit_log(
        db, actor_user=user, action="transaction.delete", resource_type="transaction", resource_id=tx.id
    )


async def save_transaction_attachment(
    db: Session, user: User, transaction_id: str, file: UploadFile
) -> Transaction:
    """Validate and save an attachment file for a transaction."""
    tx = get_transaction(db, user, transaction_id)
    verify_resource_access(db, user, tx.user_id, tx.organization_id, require_write=True)

    filename = os.path.basename(file.filename or "attachment")
    _, ext = os.path.splitext(filename.lower())
    if ext not in ALLOWED_ATTACHMENT_EXTS:
        raise ValidationError(
            f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_ATTACHMENT_EXTS))}"
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise ValidationError(f"File exceeds maximum size of {settings.MAX_UPLOAD_SIZE_MB} MB")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = f"{tx.id}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(dest_path, "wb") as f:
        f.write(content)

    tx.attachment_name = filename
    tx.attachment_path = dest_path
    db.commit()
    db.refresh(tx)
    return tx


def bulk_import_transactions_csv(
    db: Session, user: User, csv_content: str, account_id: Optional[str] = None
) -> BulkImportResult:
    """Parse CSV rows and import valid transactions into the database."""
    reader = csv.DictReader(io.StringIO(csv_content))
    imported = 0
    skipped = 0
    errors: List[str] = []

    for idx, row in enumerate(reader, start=2):
        try:
            tx_type = (row.get("transaction_type") or "expense").strip().lower()
            if tx_type not in ("expense", "income", "transfer"):
                raise ValueError(f"Invalid transaction_type '{tx_type}'")
            amount = Decimal(str(row.get("amount", "")).strip())
            if amount <= 0:
                raise ValueError("Amount must be positive")
            tx_date = date.fromisoformat(str(row.get("transaction_date", "")).strip())
            title = (row.get("title") or "").strip()
            category = (row.get("category_name") or "Other").strip()
            if not title:
                raise ValueError("Title is required")

            payload = TransactionCreate(
                transaction_type=tx_type,  # type: ignore[arg-type]
                category_name=category,
                title=title,
                amount=amount,
                currency=(row.get("currency") or user.preferred_currency).strip().upper(),
                transaction_date=tx_date,
                payment_method=(row.get("payment_method") or "bank_transfer").strip().lower(),  # type: ignore[arg-type]
                account_id=account_id,
                merchant_or_source=(row.get("merchant_or_source") or None),
                notes=(row.get("notes") or None),
            )
            create_transaction(db, user, payload)
            imported += 1
        except (ValueError, InvalidOperation, Exception) as exc:
            skipped += 1
            errors.append(f"Row {idx}: {str(exc)}")

    return BulkImportResult(imported_count=imported, skipped_count=skipped, errors=errors[:25])


def _advance_date(current: date, frequency: str) -> date:
    if frequency == "daily":
        return current + timedelta(days=1)
    if frequency == "weekly":
        return current + timedelta(weeks=1)
    if frequency == "biweekly":
        return current + timedelta(weeks=2)
    if frequency == "monthly":
        month = current.month + 1
        year = current.year + (month - 1) // 12
        month = ((month - 1) % 12) + 1
        day = min(current.day, 28)
        return date(year, month, day)
    if frequency == "quarterly":
        month = current.month + 3
        year = current.year + (month - 1) // 12
        month = ((month - 1) % 12) + 1
        day = min(current.day, 28)
        return date(year, month, day)
    return date(current.year + 1, current.month, min(current.day, 28))


def create_recurring_rule(
    db: Session, user: User, payload: RecurringTransactionCreate
) -> RecurringTransaction:
    """Create a recurring transaction schedule."""
    rule = RecurringTransaction(
        user_id=user.id,
        organization_id=payload.organization_id,
        account_id=payload.account_id,
        transaction_type=payload.transaction_type,
        category_name=payload.category_name.strip(),
        title=payload.title.strip(),
        amount=payload.amount,
        currency=payload.currency.upper(),
        payment_method=payload.payment_method,
        frequency=payload.frequency,
        start_date=payload.start_date,
        end_date=payload.end_date,
        next_run_date=payload.start_date,
        notes=payload.notes,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def execute_recurring_rule(db: Session, user: User, rule_id: str) -> Transaction:
    """Trigger a recurring rule immediately to post a real Transaction and advance next_run_date."""
    rule = (
        db.query(RecurringTransaction)
        .filter(RecurringTransaction.id == rule_id, RecurringTransaction.is_deleted.is_(False))
        .first()
    )
    if not rule:
        raise NotFoundError("Recurring transaction", rule_id)
    verify_resource_access(db, user, rule.user_id, rule.organization_id, require_write=True)

    tx = create_transaction(
        db,
        user,
        TransactionCreate(
            transaction_type=rule.transaction_type,  # type: ignore[arg-type]
            category_name=rule.category_name,
            title=rule.title,
            amount=rule.amount,
            currency=rule.currency,
            transaction_date=rule.next_run_date,
            payment_method=rule.payment_method,  # type: ignore[arg-type]
            account_id=rule.account_id,
            organization_id=rule.organization_id,
            notes=rule.notes,
            is_recurring=True,
        ),
    )
    rule.last_run_at = datetime.now(timezone.utc)
    rule.next_run_date = _advance_date(rule.next_run_date, rule.frequency)
    if rule.end_date and rule.next_run_date > rule.end_date:
        rule.is_active = False
    db.commit()
    return tx


def create_organization(db: Session, user: User, payload: OrganizationCreate) -> Organization:
    """Create a new organization and assign creator as owner."""
    slug = _slugify(payload.name)
    if db.query(Organization).filter(Organization.slug == slug).first():
        slug = f"{slug}-{uuid.uuid4().hex[:5]}"

    org = Organization(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        default_currency=payload.default_currency.upper(),
        owner_id=user.id,
    )
    db.add(org)
    db.flush()
    db.add(OrganizationMembership(organization_id=org.id, user_id=user.id, org_role="owner"))
    db.commit()
    db.refresh(org)
    return org


def add_organization_member(
    db: Session, actor: User, org_id: str, payload: OrganizationMemberAdd
) -> OrganizationMembership:
    """Add a user to an organization with a scoped role."""
    org = db.query(Organization).filter(Organization.id == org_id, Organization.is_deleted.is_(False)).first()
    if not org:
        raise NotFoundError("Organization", org_id)

    target_user = (
        db.query(User).filter(User.email == payload.user_email.lower().strip(), User.is_deleted.is_(False)).first()
    )
    if not target_user:
        raise NotFoundError("User", payload.user_email)

    existing = (
        db.query(OrganizationMembership)
        .filter(
            OrganizationMembership.organization_id == org_id,
            OrganizationMembership.user_id == target_user.id,
        )
        .first()
    )
    if existing:
        existing.org_role = payload.org_role
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing

    membership = OrganizationMembership(
        organization_id=org_id,
        user_id=target_user.id,
        org_role=payload.org_role,
    )
    db.add(membership)
    db.commit()
    db.refresh(membership)
    return membership
