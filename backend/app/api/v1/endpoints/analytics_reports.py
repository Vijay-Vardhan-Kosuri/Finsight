"""Dashboard, Cash Flow, Pandas Analytics, Reports, Notifications, and Demo Seed endpoints."""

from datetime import date, datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.analytics.anomalies import detect_expense_anomalies
from app.analytics.engine import compute_cash_flow_analytics, compute_comprehensive_analytics
from app.analytics.forecasting import forecast_cash_flow
from app.analytics.ratios import compute_financial_ratios
from app.services.reconciliation_service import reconcile_user_accounts
from app.core.database import get_db
from app.core.rbac import get_current_user, require_permissions
from app.models.auth import User
from app.models.system import Notification
from app.reports import generator
from app.seeds.demo_data import seed_demo_data_for_user
from app.services.dashboard_service import get_dashboard_summary

router = APIRouter(tags=["Analytics, Dashboard & Reports"])


class ReportGenerateRequest(BaseModel):
    report_type: str
    export_format: str
    start_date: date
    end_date: date
    title: Optional[str] = None
    organization_id: Optional[str] = None


@router.get("/dashboard")
def dashboard(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    view: str = Query(default="monthly", pattern="^(monthly|quarterly|yearly)$"),
    currency: Optional[str] = Query(default=None),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Return real-time database-calculated dashboard KPIs and charts."""
    return get_dashboard_summary(
        db,
        current_user,
        start_date=start_date,
        end_date=end_date,
        view=view,
        currency=currency,
        organization_id=organization_id,
    )


@router.get("/cash-flow")
def cash_flow(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    granularity: str = Query(default="monthly", pattern="^(monthly|quarterly|yearly)$"),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Compute Pandas cash-flow metrics and time-series."""
    return compute_cash_flow_analytics(
        db,
        current_user,
        start_date=start_date,
        end_date=end_date,
        granularity=granularity,
        organization_id=organization_id,
    )


@router.get("/analytics")
def comprehensive_analytics(
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Run full Pandas financial analytics engine."""
    return compute_comprehensive_analytics(
        db,
        current_user,
        start_date=start_date,
        end_date=end_date,
        organization_id=organization_id,
    )


@router.get("/analytics/forecast")
def analytics_forecast(
    months_ahead: int = Query(default=3, ge=1, le=24),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Forecast future monthly cash flows using linear regression."""
    return forecast_cash_flow(db, current_user, months_ahead=months_ahead, organization_id=organization_id)


@router.get("/analytics/anomalies")
def analytics_anomalies(
    z_threshold: float = Query(default=2.0, ge=1.0, le=5.0),
    organization_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Detect statistically unusual expense transactions."""
    return {"items": detect_expense_anomalies(db, current_user, z_threshold=z_threshold, organization_id=organization_id)}


@router.get("/analytics/ratios")
def analytics_ratios(
    current_user: User = Depends(require_permissions("analytics:read")),
    db: Session = Depends(get_db),
):
    """Compute personal/business financial health ratios."""
    return compute_financial_ratios(db, current_user)


@router.get("/accounts/reconcile")
def reconcile_accounts(
    current_user: User = Depends(require_permissions("accounts:read")),
    db: Session = Depends(get_db),
):
    """Reconcile all financial accounts against transaction history."""
    return {"items": reconcile_user_accounts(db, current_user)}


@router.get("/reports")
def list_reports(
    current_user: User = Depends(require_permissions("reports:read")),
    db: Session = Depends(get_db),
):
    reports = generator.list_reports(db, current_user)
    return {
        "items": [
            {
                "id": r.id,
                "title": r.title,
                "report_type": r.report_type,
                "export_format": r.export_format,
                "start_date": r.start_date.isoformat(),
                "end_date": r.end_date.isoformat(),
                "currency": r.currency,
                "file_name": r.file_name,
                "file_size_bytes": r.file_size_bytes,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ]
    }


@router.post("/reports/generate", status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: User = Depends(require_permissions("reports:export")),
    db: Session = Depends(get_db),
):
    report = generator.generate_and_save_report(
        db,
        current_user,
        report_type=payload.report_type,
        export_format=payload.export_format,
        start_date=payload.start_date,
        end_date=payload.end_date,
        title=payload.title,
        organization_id=payload.organization_id,
    )
    return {
        "id": report.id,
        "title": report.title,
        "report_type": report.report_type,
        "export_format": report.export_format,
        "file_name": report.file_name,
        "file_size_bytes": report.file_size_bytes,
        "created_at": report.created_at.isoformat(),
    }


@router.get("/reports/{report_id}/download")
def download_report(
    report_id: str,
    current_user: User = Depends(require_permissions("reports:export")),
    db: Session = Depends(get_db),
):
    report = generator.get_report_for_download(db, current_user, report_id)
    media_types = {
        "csv": "text/csv",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pdf": "application/pdf",
    }
    return FileResponse(
        path=report.file_path,
        filename=report.file_name,
        media_type=media_types.get(report.export_format, "application/octet-stream"),
    )


@router.get("/notifications")
def list_notifications(
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        query = query.filter(Notification.is_read.is_(False))
    items = query.order_by(Notification.created_at.desc()).limit(50).all()
    unread_count = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )
    return {
        "unread_count": unread_count,
        "items": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "category": n.category,
                "severity": n.severity,
                "is_read": n.is_read,
                "action_url": n.action_url,
                "created_at": n.created_at.isoformat(),
            }
            for n in items
        ],
    }


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if notif:
        notif.is_read = True
        notif.read_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "ok"}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True, "read_at": datetime.now(timezone.utc)})
    db.commit()
    return {"status": "ok"}


@router.post("/demo/seed")
def seed_demo_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Explicitly labeled sample demo data seeding utility for portfolio evaluation."""
    summary = seed_demo_data_for_user(db, current_user)
    return {"demo_data": True, **summary}
