"""Budget and financial goal management service."""

from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.rbac import record_audit_log, verify_resource_access
from app.models.auth import User
from app.models.finance import Transaction
from app.models.planning import Budget, BudgetCategory, FinancialGoal, GoalContribution
from app.models.system import Notification
from app.schemas.investments_planning import (
    BudgetCategoryStatus,
    BudgetCreate,
    BudgetStatusResponse,
    BudgetUpdate,
    FinancialGoalCreate,
    FinancialGoalResponse,
    FinancialGoalUpdate,
    GoalContributionCreate,
)


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _compute_budget_status(db: Session, budget: Budget) -> BudgetStatusResponse:
    """Calculate actual spending vs budget limits from persisted expense transactions."""
    base_tx_query = db.query(
        Transaction.category_name,
        func.coalesce(func.sum(Transaction.amount), 0),
    ).filter(
        Transaction.is_deleted.is_(False),
        Transaction.transaction_type == "expense",
        Transaction.user_id == budget.user_id,
        Transaction.transaction_date >= budget.start_date,
        Transaction.transaction_date <= budget.end_date,
    )
    if budget.organization_id:
        base_tx_query = base_tx_query.filter(Transaction.organization_id == budget.organization_id)

    rows = base_tx_query.group_by(Transaction.category_name).all()
    spent_by_cat: Dict[str, Decimal] = {
        str(cat).lower(): Decimal(str(total)) for cat, total in rows
    }
    total_spent = sum(spent_by_cat.values(), Decimal("0"))
    remaining = budget.total_limit - total_spent
    util_pct = (
        _q2((total_spent / budget.total_limit) * Decimal("100"))
        if budget.total_limit > 0
        else Decimal("0.00")
    )
    is_overspent = total_spent > budget.total_limit
    alert_triggered = util_pct >= Decimal(budget.alert_threshold_pct)

    cat_statuses: List[BudgetCategoryStatus] = []
    for bc in budget.categories:
        cat_spent = spent_by_cat.get(bc.category_name.lower(), Decimal("0"))
        cat_rem = bc.allocated_amount - cat_spent
        cat_util = (
            _q2((cat_spent / bc.allocated_amount) * Decimal("100"))
            if bc.allocated_amount > 0
            else Decimal("0.00")
        )
        cat_statuses.append(
            BudgetCategoryStatus(
                category_name=bc.category_name,
                allocated_amount=_q2(bc.allocated_amount),
                actual_spent=_q2(cat_spent),
                remaining_amount=_q2(cat_rem),
                utilization_pct=cat_util,
                is_overspent=cat_spent > bc.allocated_amount,
                alert_triggered=cat_util >= Decimal(bc.alert_threshold_pct),
            )
        )

    return BudgetStatusResponse(
        id=budget.id,
        name=budget.name,
        period_type=budget.period_type,
        start_date=budget.start_date,
        end_date=budget.end_date,
        total_limit=_q2(budget.total_limit),
        actual_spent=_q2(total_spent),
        remaining_amount=_q2(remaining),
        utilization_pct=util_pct,
        alert_threshold_pct=budget.alert_threshold_pct,
        is_overspent=is_overspent,
        alert_triggered=alert_triggered,
        currency=budget.currency,
        is_active=budget.is_active,
        notes=budget.notes,
        categories=cat_statuses,
        created_at=budget.created_at,
    )


def list_budgets(
    db: Session, user: User, active_only: bool = False, organization_id: Optional[str] = None
) -> List[BudgetStatusResponse]:
    """List budgets with live utilization calculations."""
    query = db.query(Budget).filter(Budget.is_deleted.is_(False))
    if organization_id:
        query = query.filter(Budget.organization_id == organization_id)
    else:
        query = query.filter(Budget.user_id == user.id)
    if active_only:
        query = query.filter(Budget.is_active.is_(True))
    budgets = query.order_by(Budget.start_date.desc()).all()
    return [_compute_budget_status(db, b) for b in budgets]


def create_budget(db: Session, user: User, payload: BudgetCreate) -> BudgetStatusResponse:
    """Create a monthly, annual, or custom budget with optional category allocations."""
    if payload.end_date < payload.start_date:
        raise ValidationError("Budget end_date must be on or after start_date")

    budget = Budget(
        user_id=user.id,
        organization_id=payload.organization_id,
        name=payload.name.strip(),
        period_type=payload.period_type,
        start_date=payload.start_date,
        end_date=payload.end_date,
        total_limit=payload.total_limit,
        alert_threshold_pct=payload.alert_threshold_pct,
        currency=payload.currency.upper(),
        notes=payload.notes,
    )
    db.add(budget)
    db.flush()

    for cat in payload.categories:
        db.add(
            BudgetCategory(
                budget_id=budget.id,
                category_name=cat.category_name.strip(),
                allocated_amount=cat.allocated_amount,
                alert_threshold_pct=cat.alert_threshold_pct,
            )
        )

    db.commit()
    db.refresh(budget)
    status_resp = _compute_budget_status(db, budget)

    if status_resp.is_overspent or status_resp.alert_triggered:
        severity = "critical" if status_resp.is_overspent else "warning"
        db.add(
            Notification(
                user_id=user.id,
                title=f"Budget Alert: {budget.name}",
                message=(
                    f"Budget '{budget.name}' is at {status_resp.utilization_pct}% utilization "
                    f"({status_resp.actual_spent} / {status_resp.total_limit} {budget.currency})."
                ),
                category="budget_alert",
                severity=severity,
                action_url="/budgets",
            )
        )
        db.commit()

    record_audit_log(
        db, actor_user=user, action="budget.create", resource_type="budget", resource_id=budget.id
    )
    return status_resp


def update_budget(
    db: Session, user: User, budget_id: str, payload: BudgetUpdate
) -> BudgetStatusResponse:
    """Update a budget's limits, threshold, or category allocations."""
    budget = db.query(Budget).filter(Budget.id == budget_id, Budget.is_deleted.is_(False)).first()
    if not budget:
        raise NotFoundError("Budget", budget_id)
    verify_resource_access(db, user, budget.user_id, budget.organization_id, require_write=True)

    if payload.name is not None:
        budget.name = payload.name.strip()
    if payload.total_limit is not None:
        budget.total_limit = payload.total_limit
    if payload.alert_threshold_pct is not None:
        budget.alert_threshold_pct = payload.alert_threshold_pct
    if payload.is_active is not None:
        budget.is_active = payload.is_active
    if payload.notes is not None:
        budget.notes = payload.notes

    if payload.categories is not None:
        db.query(BudgetCategory).filter(BudgetCategory.budget_id == budget.id).delete()
        for cat in payload.categories:
            db.add(
                BudgetCategory(
                    budget_id=budget.id,
                    category_name=cat.category_name.strip(),
                    allocated_amount=cat.allocated_amount,
                    alert_threshold_pct=cat.alert_threshold_pct,
                )
            )

    db.commit()
    db.refresh(budget)
    return _compute_budget_status(db, budget)


def delete_budget(db: Session, user: User, budget_id: str) -> None:
    """Soft-delete a budget."""
    budget = db.query(Budget).filter(Budget.id == budget_id, Budget.is_deleted.is_(False)).first()
    if not budget:
        raise NotFoundError("Budget", budget_id)
    verify_resource_access(db, user, budget.user_id, budget.organization_id, require_write=True)
    budget.is_deleted = True
    budget.deleted_at = datetime.now(timezone.utc)
    budget.is_active = False
    db.commit()


def to_goal_response(goal: FinancialGoal) -> FinancialGoalResponse:
    """Compute remaining amount, completion %, and required monthly savings."""
    remaining = max(Decimal("0.00"), goal.target_amount - goal.current_amount)
    pct = (
        min(Decimal("100.00"), _q2((goal.current_amount / goal.target_amount) * Decimal("100")))
        if goal.target_amount > 0
        else Decimal("0.00")
    )
    today = date.today()
    months_left = max(
        1,
        (goal.target_date.year - today.year) * 12 + (goal.target_date.month - today.month),
    )
    monthly_req = _q2(remaining / Decimal(months_left)) if remaining > 0 else Decimal("0.00")

    return FinancialGoalResponse(
        id=goal.id,
        user_id=goal.user_id,
        name=goal.name,
        goal_type=goal.goal_type,
        target_amount=_q2(goal.target_amount),
        current_amount=_q2(goal.current_amount),
        remaining_amount=_q2(remaining),
        completion_pct=pct,
        monthly_required=monthly_req,
        currency=goal.currency,
        target_date=goal.target_date,
        status=goal.status,
        priority=goal.priority,
        notes=goal.notes,
        created_at=goal.created_at,
    )


def list_goals(db: Session, user: User, organization_id: Optional[str] = None) -> List[FinancialGoalResponse]:
    """List financial goals for a user or organization."""
    query = db.query(FinancialGoal).filter(FinancialGoal.is_deleted.is_(False))
    if organization_id:
        query = query.filter(FinancialGoal.organization_id == organization_id)
    else:
        query = query.filter(FinancialGoal.user_id == user.id)
    goals = query.order_by(FinancialGoal.target_date.asc()).all()
    return [to_goal_response(g) for g in goals]


def create_goal(db: Session, user: User, payload: FinancialGoalCreate) -> FinancialGoalResponse:
    """Create a financial goal."""
    status_val = "completed" if payload.current_amount >= payload.target_amount else "active"
    goal = FinancialGoal(
        user_id=user.id,
        organization_id=payload.organization_id,
        name=payload.name.strip(),
        goal_type=payload.goal_type,
        target_amount=payload.target_amount,
        current_amount=payload.current_amount,
        currency=payload.currency.upper(),
        target_date=payload.target_date,
        status=status_val,
        priority=payload.priority,
        notes=payload.notes,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    record_audit_log(
        db, actor_user=user, action="goal.create", resource_type="financial_goal", resource_id=goal.id
    )
    return to_goal_response(goal)


def update_goal(
    db: Session, user: User, goal_id: str, payload: FinancialGoalUpdate
) -> FinancialGoalResponse:
    """Update a financial goal."""
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.is_deleted.is_(False))
        .first()
    )
    if not goal:
        raise NotFoundError("Financial goal", goal_id)
    verify_resource_access(db, user, goal.user_id, goal.organization_id, require_write=True)

    if payload.name is not None:
        goal.name = payload.name.strip()
    if payload.target_amount is not None:
        goal.target_amount = payload.target_amount
    if payload.target_date is not None:
        goal.target_date = payload.target_date
    if payload.status is not None:
        goal.status = payload.status
    if payload.priority is not None:
        goal.priority = payload.priority
    if payload.notes is not None:
        goal.notes = payload.notes

    if goal.current_amount >= goal.target_amount and goal.status == "active":
        goal.status = "completed"

    db.commit()
    db.refresh(goal)
    return to_goal_response(goal)


def record_goal_contribution(
    db: Session, user: User, goal_id: str, payload: GoalContributionCreate
) -> FinancialGoalResponse:
    """Record a contribution toward a goal and trigger milestone notification if completed."""
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.is_deleted.is_(False))
        .first()
    )
    if not goal:
        raise NotFoundError("Financial goal", goal_id)
    verify_resource_access(db, user, goal.user_id, goal.organization_id, require_write=True)

    contrib = GoalContribution(
        goal_id=goal.id,
        user_id=user.id,
        amount=payload.amount,
        contribution_date=payload.contribution_date,
        notes=payload.notes,
    )
    db.add(contrib)
    goal.current_amount = goal.current_amount + payload.amount
    if goal.current_amount >= goal.target_amount and goal.status != "completed":
        goal.status = "completed"
        db.add(
            Notification(
                user_id=user.id,
                title=f"Goal Achieved: {goal.name}",
                message=f"Congratulations! You reached your target of {goal.target_amount} {goal.currency}.",
                category="goal_milestone",
                severity="success",
                action_url="/goals",
            )
        )

    db.commit()
    db.refresh(goal)
    return to_goal_response(goal)


def list_goal_contributions(db: Session, user: User, goal_id: str) -> List[GoalContribution]:
    """List contributions for a financial goal."""
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.is_deleted.is_(False))
        .first()
    )
    if not goal:
        raise NotFoundError("Financial goal", goal_id)
    verify_resource_access(db, user, goal.user_id, goal.organization_id, require_write=False)
    return (
        db.query(GoalContribution)
        .filter(GoalContribution.goal_id == goal_id)
        .order_by(GoalContribution.contribution_date.desc())
        .all()
    )


def delete_goal(db: Session, user: User, goal_id: str) -> None:
    """Soft-delete a financial goal."""
    goal = (
        db.query(FinancialGoal)
        .filter(FinancialGoal.id == goal_id, FinancialGoal.is_deleted.is_(False))
        .first()
    )
    if not goal:
        raise NotFoundError("Financial goal", goal_id)
    verify_resource_access(db, user, goal.user_id, goal.organization_id, require_write=True)
    goal.is_deleted = True
    goal.deleted_at = datetime.now(timezone.utc)
    db.commit()
