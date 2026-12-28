"""Financial report generation and export service (CSV, Excel, PDF)."""

import csv
from datetime import date
import os
from typing import Any, Dict, List, Optional, Tuple
import uuid
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.analytics.engine import compute_cash_flow_analytics, compute_comprehensive_analytics
from app.core.config import get_settings
from app.core.exceptions import NotFoundError, ValidationError
from app.core.rbac import record_audit_log, verify_resource_access
from app.models.auth import User
from app.models.finance import FinancialAccount, Transaction
from app.models.investment import Investment
from app.models.system import Report
from app.services.planning_service import list_budgets

settings = get_settings()

VALID_REPORT_TYPES = {
    "monthly",
    "annual",
    "expense",
    "income",
    "investment",
    "budget",
    "cash_flow",
    "net_worth",
}
VALID_FORMATS = {"csv", "xlsx", "pdf"}


def _gather_report_rows(
    db: Session,
    user: User,
    report_type: str,
    start_date: date,
    end_date: date,
    organization_id: Optional[str] = None,
) -> Tuple[List[str], List[List[Any]], Dict[str, Any]]:
    """Collect tabular rows and summary metadata directly from database records."""
    if report_type in ("expense", "income", "monthly", "annual"):
        q = db.query(Transaction).filter(
            Transaction.is_deleted.is_(False),
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
        )
        if organization_id:
            q = q.filter(Transaction.organization_id == organization_id)
        else:
            q = q.filter(Transaction.user_id == user.id)
        if report_type == "expense":
            q = q.filter(Transaction.transaction_type == "expense")
        elif report_type == "income":
            q = q.filter(Transaction.transaction_type == "income")

        txs = q.order_by(Transaction.transaction_date.desc()).all()
        headers = ["Date", "Type", "Category", "Title", "Amount", "Currency", "Payment Method", "Merchant/Source"]
        rows = [
            [
                tx.transaction_date.isoformat(),
                tx.transaction_type,
                tx.category_name,
                tx.title,
                f"{tx.amount:.2f}",
                tx.currency,
                tx.payment_method,
                tx.merchant_or_source or "",
            ]
            for tx in txs
        ]
        total_amt = sum(float(t.amount) for t in txs)
        return headers, rows, {"record_count": len(txs), "total_amount": round(total_amt, 2)}

    if report_type == "investment":
        q = db.query(Investment).filter(Investment.is_deleted.is_(False))
        if organization_id:
            q = q.filter(Investment.organization_id == organization_id)
        else:
            q = q.filter(Investment.user_id == user.id)
        holdings = q.order_by(Investment.name.asc()).all()
        headers = [
            "Name",
            "Symbol",
            "Asset Type",
            "Quantity",
            "Invested Amount",
            "Current Valuation",
            "Unrealized Gain",
            "Realized Gain",
            "Valuation Source",
        ]
        rows = [
            [
                h.name,
                h.symbol or "-",
                h.asset_type,
                f"{h.quantity:.4f}",
                f"{h.invested_amount:.2f}",
                f"{h.current_valuation:.2f}",
                f"{(h.current_valuation - h.invested_amount):.2f}",
                f"{h.realized_gain:.2f}",
                h.valuation_source,
            ]
            for h in holdings
        ]
        return headers, rows, {"holdings_count": len(holdings)}

    if report_type == "budget":
        budgets = list_budgets(db, user, organization_id=organization_id)
        headers = ["Budget Name", "Period", "Start", "End", "Limit", "Actual Spent", "Remaining", "Utilization %", "Overspent"]
        rows = [
            [
                b.name,
                b.period_type,
                b.start_date.isoformat(),
                b.end_date.isoformat(),
                f"{b.total_limit:.2f}",
                f"{b.actual_spent:.2f}",
                f"{b.remaining_amount:.2f}",
                f"{b.utilization_pct:.2f}%",
                "Yes" if b.is_overspent else "No",
            ]
            for b in budgets
        ]
        return headers, rows, {"budgets_count": len(budgets)}

    if report_type == "cash_flow":
        cf = compute_cash_flow_analytics(
            db, user, start_date=start_date, end_date=end_date, organization_id=organization_id
        )
        headers = ["Period", "Inflows", "Outflows", "Net Cash Flow", "Savings Rate %"]
        rows = [
            [
                item["period"],
                f"{item['inflows']:.2f}",
                f"{item['outflows']:.2f}",
                f"{item['net_cash_flow']:.2f}",
                f"{item['savings_rate_pct']:.2f}%",
            ]
            for item in cf["series"]
        ]
        return headers, rows, {
            "total_inflows": cf["total_inflows"],
            "total_outflows": cf["total_outflows"],
            "net_cash_flow": cf["net_cash_flow"],
        }

    # net_worth
    accts = db.query(FinancialAccount).filter(
        FinancialAccount.is_deleted.is_(False), FinancialAccount.user_id == user.id
    ).all()
    invs = db.query(Investment).filter(
        Investment.is_deleted.is_(False), Investment.user_id == user.id
    ).all()
    headers = ["Asset / Account", "Category", "Valuation / Balance", "Currency"]
    rows: List[List[Any]] = [
        [a.name, f"Account ({a.account_type})", f"{a.current_balance:.2f}", a.currency] for a in accts
    ] + [
        [i.name, f"Investment ({i.asset_type})", f"{i.current_valuation:.2f}", i.currency] for i in invs
    ]
    net_worth = sum(float(a.current_balance) for a in accts) + sum(float(i.current_valuation) for i in invs)
    return headers, rows, {"net_worth": round(net_worth, 2)}


def generate_and_save_report(
    db: Session,
    user: User,
    *,
    report_type: str,
    export_format: str,
    start_date: date,
    end_date: date,
    title: Optional[str] = None,
    organization_id: Optional[str] = None,
) -> Report:
    """Generate a CSV, Excel, or PDF report and persist metadata to the reports table."""
    if report_type not in VALID_REPORT_TYPES:
        raise ValidationError(f"Unsupported report_type '{report_type}'")
    if export_format not in VALID_FORMATS:
        raise ValidationError(f"Unsupported export_format '{export_format}'")
    if end_date < start_date:
        raise ValidationError("end_date must be on or after start_date")

    headers, rows, summary = _gather_report_rows(
        db, user, report_type, start_date, end_date, organization_id
    )

    os.makedirs(settings.EXPORT_DIR, exist_ok=True)
    report_title = title or f"FinSight {report_type.replace('_', ' ').title()} Report ({start_date} to {end_date})"
    file_name = f"finsight_{report_type}_{uuid.uuid4().hex[:8]}.{export_format}"
    file_path = os.path.join(settings.EXPORT_DIR, file_name)

    if export_format == "csv":
        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            writer.writerows(rows)

    elif export_format == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = report_type.title()
        ws.append(headers)
        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
        for row in rows:
            ws.append(row)
        wb.save(file_path)

    elif export_format == "pdf":
        doc = SimpleDocTemplate(file_path, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = [
            Paragraph(report_title, styles["Title"]),
            Paragraph(f"Generated for: {user.full_name} ({user.email})", styles["Normal"]),
            Paragraph(f"Period: {start_date.isoformat()} to {end_date.isoformat()}", styles["Normal"]),
            Spacer(1, 12),
        ]
        table_data = [headers] + (rows[:100] if rows else [["No records found for selected period"] + [""] * (len(headers) - 1)])
        tbl = Table(table_data, repeatRows=1)
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ]
            )
        )
        elements.append(tbl)
        doc.build(elements)

    file_size = os.path.getsize(file_path)
    report = Report(
        user_id=user.id,
        organization_id=organization_id,
        title=report_title,
        report_type=report_type,
        export_format=export_format,
        start_date=start_date,
        end_date=end_date,
        currency=user.preferred_currency,
        file_path=file_path,
        file_name=file_name,
        file_size_bytes=file_size,
        status="completed",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    record_audit_log(
        db,
        actor_user=user,
        action="report.export",
        resource_type="report",
        resource_id=report.id,
        details=f"Generated {export_format} {report_type} report ({summary})",
    )
    return report


def list_reports(db: Session, user: User) -> List[Report]:
    """List reports generated by the user."""
    return (
        db.query(Report)
        .filter(Report.user_id == user.id)
        .order_by(Report.created_at.desc())
        .limit(50)
        .all()
    )


def get_report_for_download(db: Session, user: User, report_id: str) -> Report:
    """Verify report ownership and return Report record."""
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise NotFoundError("Report", report_id)
    verify_resource_access(db, user, report.user_id, report.organization_id, require_write=False)
    if not os.path.exists(report.file_path):
        raise NotFoundError("Report file", report.file_name)
    return report
