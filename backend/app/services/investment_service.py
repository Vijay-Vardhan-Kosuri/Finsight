"""Investment portfolio service with explicit valuation data-source interface."""

from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.core.rbac import record_audit_log, verify_resource_access
from app.models.auth import User
from app.models.investment import Investment, InvestmentTransaction
from app.schemas.investments_planning import (
    InvestmentCreate,
    InvestmentResponse,
    InvestmentTradeRequest,
    InvestmentUpdate,
    PortfolioAllocationItem,
    PortfolioSummaryResponse,
)


class MarketDataProvider(ABC):
    """Interface for sourcing asset valuations without fabricating live market prices."""

    @abstractmethod
    def get_source_name(self) -> str:
        """Return canonical valuation_source identifier."""

    @abstractmethod
    def fetch_price(self, symbol: str, currency: str) -> Optional[Decimal]:
        """Return verified unit price if available, or None if not configured."""


class ExternalMarketDataInterface(MarketDataProvider):
    """External market feed integration interface (requires configured API key)."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        self.api_key = api_key

    def get_source_name(self) -> str:
        return "external_api"

    def fetch_price(self, symbol: str, currency: str) -> Optional[Decimal]:
        if not self.api_key:
            return None
        return None


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def to_investment_response(inv: Investment) -> InvestmentResponse:
    """Compute unrealized gain & return percentage from persisted valuation."""
    unrealized = inv.current_valuation - inv.invested_amount
    if inv.invested_amount > Decimal("0"):
        unrealized_pct = _q2((unrealized / inv.invested_amount) * Decimal("100"))
    else:
        unrealized_pct = Decimal("0.00")

    return InvestmentResponse(
        id=inv.id,
        user_id=inv.user_id,
        organization_id=inv.organization_id,
        name=inv.name,
        symbol=inv.symbol,
        asset_type=inv.asset_type,
        quantity=inv.quantity,
        average_buy_price=inv.average_buy_price,
        invested_amount=_q2(inv.invested_amount),
        current_unit_price=inv.current_unit_price,
        current_valuation=_q2(inv.current_valuation),
        realized_gain=_q2(inv.realized_gain),
        unrealized_gain=_q2(unrealized),
        unrealized_return_pct=unrealized_pct,
        currency=inv.currency,
        valuation_source=inv.valuation_source,
        valuation_updated_at=inv.valuation_updated_at,
        purchase_date=inv.purchase_date,
        maturity_date=inv.maturity_date,
        interest_rate=inv.interest_rate,
        notes=inv.notes,
        created_at=inv.created_at,
    )


def list_investments(
    db: Session, user: User, asset_type: Optional[str] = None, organization_id: Optional[str] = None
) -> List[InvestmentResponse]:
    """List investment holdings for a user or organization."""
    query = db.query(Investment).filter(Investment.is_deleted.is_(False))
    if organization_id:
        query = query.filter(Investment.organization_id == organization_id)
    else:
        query = query.filter(Investment.user_id == user.id)
    if asset_type:
        query = query.filter(Investment.asset_type == asset_type)
    holdings = query.order_by(Investment.created_at.desc()).all()
    return [to_investment_response(h) for h in holdings]


def create_investment(db: Session, user: User, payload: InvestmentCreate) -> InvestmentResponse:
    """Create a new investment holding and record its initial buy transaction."""
    unit_price = payload.current_unit_price or payload.average_buy_price
    invested = payload.quantity * payload.average_buy_price
    valuation = payload.quantity * unit_price
    now = datetime.now(timezone.utc)

    inv = Investment(
        user_id=user.id,
        organization_id=payload.organization_id,
        account_id=payload.account_id,
        name=payload.name.strip(),
        symbol=payload.symbol.upper().strip() if payload.symbol else None,
        asset_type=payload.asset_type,
        quantity=payload.quantity,
        average_buy_price=payload.average_buy_price,
        invested_amount=invested,
        current_unit_price=unit_price,
        current_valuation=valuation,
        realized_gain=Decimal("0.0000"),
        currency=payload.currency.upper(),
        valuation_source=payload.valuation_source,
        valuation_updated_at=now,
        purchase_date=payload.purchase_date or date.today(),
        maturity_date=payload.maturity_date,
        interest_rate=payload.interest_rate,
        notes=payload.notes,
    )
    db.add(inv)
    db.flush()

    db.add(
        InvestmentTransaction(
            investment_id=inv.id,
            user_id=user.id,
            action="buy",
            quantity=payload.quantity,
            unit_price=payload.average_buy_price,
            total_amount=invested,
            fees=Decimal("0.0000"),
            realized_pnl=Decimal("0.0000"),
            transaction_date=payload.purchase_date or date.today(),
            valuation_source=payload.valuation_source,
            notes="Initial position",
        )
    )
    db.commit()
    db.refresh(inv)
    record_audit_log(
        db, actor_user=user, action="investment.create", resource_type="investment", resource_id=inv.id
    )
    return to_investment_response(inv)


def update_investment(
    db: Session, user: User, investment_id: str, payload: InvestmentUpdate
) -> InvestmentResponse:
    """Update holding metadata or valuation with explicit valuation_source."""
    inv = (
        db.query(Investment)
        .filter(Investment.id == investment_id, Investment.is_deleted.is_(False))
        .first()
    )
    if not inv:
        raise NotFoundError("Investment", investment_id)
    verify_resource_access(db, user, inv.user_id, inv.organization_id, require_write=True)

    if payload.name is not None:
        inv.name = payload.name.strip()
    if payload.symbol is not None:
        inv.symbol = payload.symbol.upper().strip()
    if payload.maturity_date is not None:
        inv.maturity_date = payload.maturity_date
    if payload.interest_rate is not None:
        inv.interest_rate = payload.interest_rate
    if payload.notes is not None:
        inv.notes = payload.notes

    if payload.current_unit_price is not None:
        inv.current_unit_price = payload.current_unit_price
        inv.current_valuation = inv.quantity * payload.current_unit_price
        inv.valuation_source = payload.valuation_source or inv.valuation_source
        inv.valuation_updated_at = datetime.now(timezone.utc)
        db.add(
            InvestmentTransaction(
                investment_id=inv.id,
                user_id=user.id,
                action="valuation_update",
                quantity=inv.quantity,
                unit_price=payload.current_unit_price,
                total_amount=inv.current_valuation,
                fees=Decimal("0.0000"),
                realized_pnl=Decimal("0.0000"),
                transaction_date=date.today(),
                valuation_source=inv.valuation_source,
                notes="Valuation updated",
            )
        )

    db.commit()
    db.refresh(inv)
    return to_investment_response(inv)


def record_investment_trade(
    db: Session, user: User, investment_id: str, payload: InvestmentTradeRequest
) -> InvestmentResponse:
    """Record a buy, sell, or dividend transaction and accurately update realized/unrealized P&L."""
    inv = (
        db.query(Investment)
        .filter(Investment.id == investment_id, Investment.is_deleted.is_(False))
        .first()
    )
    if not inv:
        raise NotFoundError("Investment", investment_id)
    verify_resource_access(db, user, inv.user_id, inv.organization_id, require_write=True)

    total = payload.quantity * payload.unit_price
    realized_pnl = Decimal("0.0000")

    if payload.action == "buy":
        new_qty = inv.quantity + payload.quantity
        new_invested = inv.invested_amount + total + payload.fees
        inv.quantity = new_qty
        inv.invested_amount = new_invested
        inv.average_buy_price = new_invested / new_qty if new_qty > 0 else Decimal("0")
        inv.current_unit_price = payload.unit_price
        inv.current_valuation = new_qty * payload.unit_price
        inv.valuation_source = payload.valuation_source
        inv.valuation_updated_at = datetime.now(timezone.utc)

    elif payload.action == "sell":
        if payload.quantity > inv.quantity:
            raise ValidationError(
                f"Cannot sell {payload.quantity} units when only {inv.quantity} units are held"
            )
        cost_basis_sold = payload.quantity * inv.average_buy_price
        net_proceeds = total - payload.fees
        realized_pnl = net_proceeds - cost_basis_sold
        inv.realized_gain = inv.realized_gain + realized_pnl
        inv.quantity = inv.quantity - payload.quantity
        inv.invested_amount = max(Decimal("0"), inv.invested_amount - cost_basis_sold)
        inv.current_unit_price = payload.unit_price
        inv.current_valuation = inv.quantity * payload.unit_price
        inv.valuation_source = payload.valuation_source
        inv.valuation_updated_at = datetime.now(timezone.utc)

    elif payload.action == "dividend":
        realized_pnl = total - payload.fees
        inv.realized_gain = inv.realized_gain + realized_pnl

    db.add(
        InvestmentTransaction(
            investment_id=inv.id,
            user_id=user.id,
            action=payload.action,
            quantity=payload.quantity,
            unit_price=payload.unit_price,
            total_amount=total,
            fees=payload.fees,
            realized_pnl=realized_pnl,
            transaction_date=payload.transaction_date,
            valuation_source=payload.valuation_source,
            notes=payload.notes,
        )
    )
    db.commit()
    db.refresh(inv)
    record_audit_log(
        db,
        actor_user=user,
        action=f"investment.{payload.action}",
        resource_type="investment",
        resource_id=inv.id,
    )
    return to_investment_response(inv)


def delete_investment(db: Session, user: User, investment_id: str) -> None:
    """Soft-delete an investment holding."""
    inv = (
        db.query(Investment)
        .filter(Investment.id == investment_id, Investment.is_deleted.is_(False))
        .first()
    )
    if not inv:
        raise NotFoundError("Investment", investment_id)
    verify_resource_access(db, user, inv.user_id, inv.organization_id, require_write=True)
    inv.is_deleted = True
    inv.deleted_at = datetime.now(timezone.utc)
    db.commit()


def list_investment_transactions(
    db: Session, user: User, investment_id: str
) -> List[InvestmentTransaction]:
    """Return historical transactions for a given investment."""
    inv = (
        db.query(Investment)
        .filter(Investment.id == investment_id, Investment.is_deleted.is_(False))
        .first()
    )
    if not inv:
        raise NotFoundError("Investment", investment_id)
    verify_resource_access(db, user, inv.user_id, inv.organization_id, require_write=False)
    return (
        db.query(InvestmentTransaction)
        .filter(InvestmentTransaction.investment_id == investment_id)
        .order_by(InvestmentTransaction.transaction_date.desc(), InvestmentTransaction.created_at.desc())
        .all()
    )


def get_portfolio_summary(
    db: Session, user: User, organization_id: Optional[str] = None
) -> PortfolioSummaryResponse:
    """Aggregate portfolio valuation, realized vs unrealized returns, and asset allocation."""
    holdings = list_investments(db, user, organization_id=organization_id)
    total_invested = sum((h.invested_amount for h in holdings), Decimal("0"))
    total_val = sum((h.current_valuation for h in holdings), Decimal("0"))
    total_unrealized = sum((h.unrealized_gain for h in holdings), Decimal("0"))
    total_realized = sum((h.realized_gain for h in holdings), Decimal("0"))
    overall_pct = (
        _q2((total_unrealized / total_invested) * Decimal("100"))
        if total_invested > 0
        else Decimal("0.00")
    )

    by_type: Dict[str, Dict[str, Decimal]] = defaultdict(
        lambda: {
            "invested": Decimal("0"),
            "valuation": Decimal("0"),
            "unrealized": Decimal("0"),
            "realized": Decimal("0"),
        }
    )
    sources_count: Dict[str, int] = defaultdict(int)
    for h in holdings:
        by_type[h.asset_type]["invested"] += h.invested_amount
        by_type[h.asset_type]["valuation"] += h.current_valuation
        by_type[h.asset_type]["unrealized"] += h.unrealized_gain
        by_type[h.asset_type]["realized"] += h.realized_gain
        sources_count[h.valuation_source] += 1

    allocation = []
    for asset_type, stats in sorted(by_type.items()):
        pct = (
            _q2((stats["valuation"] / total_val) * Decimal("100"))
            if total_val > 0
            else Decimal("0.00")
        )
        allocation.append(
            PortfolioAllocationItem(
                asset_type=asset_type,
                invested_amount=_q2(stats["invested"]),
                current_valuation=_q2(stats["valuation"]),
                allocation_pct=pct,
                unrealized_gain=_q2(stats["unrealized"]),
                realized_gain=_q2(stats["realized"]),
            )
        )

    return PortfolioSummaryResponse(
        total_invested=_q2(total_invested),
        total_current_valuation=_q2(total_val),
        total_unrealized_gain=_q2(total_unrealized),
        total_realized_gain=_q2(total_realized),
        overall_return_pct=overall_pct,
        holdings_count=len(holdings),
        allocation=allocation,
        valuation_sources_breakdown=dict(sources_count),
    )
