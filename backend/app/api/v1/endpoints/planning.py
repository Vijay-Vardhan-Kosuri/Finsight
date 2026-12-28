"""Budgets and financial goals endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import require_permissions
from app.models.auth import User
from app.schemas.investments_planning import (
    BudgetCreate,
    BudgetStatusResponse,
    BudgetUpdate,
    FinancialGoalCreate,
    FinancialGoalResponse,
    FinancialGoalUpdate,
    GoalContributionCreate,
    GoalContributionResponse,
)
from app.services import planning_service

router = APIRouter(tags=["Budgets & Goals"])


@router.get("/budgets", response_model=list[BudgetStatusResponse])
def list_budgets(
    active_only: bool = Query(default=False),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("budgets:read")),
    db: Session = Depends(get_db),
):
    return planning_service.list_budgets(
        db, current_user, active_only=active_only, organization_id=organization_id
    )


@router.post("/budgets", response_model=BudgetStatusResponse, status_code=status.HTTP_201_CREATED)
def create_budget(
    payload: BudgetCreate,
    current_user: User = Depends(require_permissions("budgets:manage")),
    db: Session = Depends(get_db),
):
    return planning_service.create_budget(db, current_user, payload)


@router.put("/budgets/{budget_id}", response_model=BudgetStatusResponse)
def update_budget(
    budget_id: str,
    payload: BudgetUpdate,
    current_user: User = Depends(require_permissions("budgets:manage")),
    db: Session = Depends(get_db),
):
    return planning_service.update_budget(db, current_user, budget_id, payload)


@router.delete("/budgets/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: str,
    current_user: User = Depends(require_permissions("budgets:manage")),
    db: Session = Depends(get_db),
):
    planning_service.delete_budget(db, current_user, budget_id)


@router.get("/goals", response_model=list[FinancialGoalResponse])
def list_goals(
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("goals:read")),
    db: Session = Depends(get_db),
):
    return planning_service.list_goals(db, current_user, organization_id=organization_id)


@router.post("/goals", response_model=FinancialGoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(
    payload: FinancialGoalCreate,
    current_user: User = Depends(require_permissions("goals:manage")),
    db: Session = Depends(get_db),
):
    return planning_service.create_goal(db, current_user, payload)


@router.put("/goals/{goal_id}", response_model=FinancialGoalResponse)
def update_goal(
    goal_id: str,
    payload: FinancialGoalUpdate,
    current_user: User = Depends(require_permissions("goals:manage")),
    db: Session = Depends(get_db),
):
    return planning_service.update_goal(db, current_user, goal_id, payload)


@router.post("/goals/{goal_id}/contributions", response_model=FinancialGoalResponse)
def add_contribution(
    goal_id: str,
    payload: GoalContributionCreate,
    current_user: User = Depends(require_permissions("goals:manage")),
    db: Session = Depends(get_db),
):
    return planning_service.record_goal_contribution(db, current_user, goal_id, payload)


@router.get("/goals/{goal_id}/contributions", response_model=list[GoalContributionResponse])
def list_contributions(
    goal_id: str,
    current_user: User = Depends(require_permissions("goals:read")),
    db: Session = Depends(get_db),
):
    return planning_service.list_goal_contributions(db, current_user, goal_id)


@router.delete("/goals/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: str,
    current_user: User = Depends(require_permissions("goals:manage")),
    db: Session = Depends(get_db),
):
    planning_service.delete_goal(db, current_user, goal_id)
