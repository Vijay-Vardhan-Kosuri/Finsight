"""Investment portfolio management endpoints."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rbac import require_permissions
from app.models.auth import User
from app.schemas.investments_planning import (
    InvestmentCreate,
    InvestmentResponse,
    InvestmentTradeRequest,
    InvestmentTransactionResponse,
    InvestmentUpdate,
    PortfolioSummaryResponse,
)
from app.services import investment_service

router = APIRouter(prefix="/investments", tags=["Investments"])


@router.get("", response_model=list[InvestmentResponse])
def list_investments(
    asset_type: Optional[str] = Query(default=None),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("investments:read")),
    db: Session = Depends(get_db),
):
    return investment_service.list_investments(
        db, current_user, asset_type=asset_type, organization_id=organization_id
    )


@router.get("/summary", response_model=PortfolioSummaryResponse)
def portfolio_summary(
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("investments:read")),
    db: Session = Depends(get_db),
):
    return investment_service.get_portfolio_summary(db, current_user, organization_id=organization_id)


@router.get("/market-data/status")
def market_data_provider_status(
    _current_user: User = Depends(require_permissions("investments:read")),
):
    """Report configured market data source status without fabricating live prices."""
    provider = investment_service.ExternalMarketDataInterface(api_key=None)
    return {
        "external_feed_configured": False,
        "provider_interface": provider.get_source_name(),
        "supported_valuation_sources": ["manual", "imported", "external_api"],
        "message": "External market feed API key is not configured. Use manual or imported valuations.",
    }


@router.post("", response_model=InvestmentResponse, status_code=status.HTTP_201_CREATED)
def create_investment(
    payload: InvestmentCreate,
    current_user: User = Depends(require_permissions("investments:manage")),
    db: Session = Depends(get_db),
):
    return investment_service.create_investment(db, current_user, payload)


@router.put("/{investment_id}", response_model=InvestmentResponse)
def update_investment(
    investment_id: str,
    payload: InvestmentUpdate,
    current_user: User = Depends(require_permissions("investments:manage")),
    db: Session = Depends(get_db),
):
    return investment_service.update_investment(db, current_user, investment_id, payload)


@router.post("/{investment_id}/trade", response_model=InvestmentResponse)
def record_trade(
    investment_id: str,
    payload: InvestmentTradeRequest,
    current_user: User = Depends(require_permissions("investments:manage")),
    db: Session = Depends(get_db),
):
    return investment_service.record_investment_trade(db, current_user, investment_id, payload)


@router.get("/{investment_id}/transactions", response_model=list[InvestmentTransactionResponse])
def get_investment_history(
    investment_id: str,
    current_user: User = Depends(require_permissions("investments:read")),
    db: Session = Depends(get_db),
):
    return investment_service.list_investment_transactions(db, current_user, investment_id)


@router.delete("/{investment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_investment(
    investment_id: str,
    current_user: User = Depends(require_permissions("investments:manage")),
    db: Session = Depends(get_db),
):
    investment_service.delete_investment(db, current_user, investment_id)
