import csv
import io
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, extract
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.client import Client
from app.models.invoice import Invoice, InvoiceStatus, InvoiceLineItem
from app.models.payment import Payment
from app.models.recurring import RecurringInvoice
from app.models.service import Service
from app.models.work_item import WorkItem
from app.models.user import User
from app.utils.auth import require_permission

router = APIRouter()


@router.get("/monthly-revenue")
def monthly_revenue(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
    year: int = Query(default=None),
    month: int = Query(default=None),
):
    today = date.today()
    year = year or today.year
    month = month or today.month
    result = db.query(func.coalesce(func.sum(Invoice.gross_amount), 0)).filter(
        extract("year", Invoice.invoice_date) == year,
        extract("month", Invoice.invoice_date) == month,
        Invoice.status.notin_([InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED]),
    ).scalar()
    return {"year": year, "month": month, "revenue": float(result or 0)}


@router.get("/outstanding")
def outstanding_invoices(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.client))
        .filter(Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE]))
        .all()
    )
    return [
        {
            "invoice_number": i.invoice_number,
            "client": i.client.name if i.client else "",
            "gross_amount": float(i.gross_amount),
            "amount_paid": float(i.amount_paid),
            "outstanding": float(i.gross_amount - i.amount_paid),
            "due_date": str(i.due_date),
            "status": i.status.value,
        }
        for i in invoices
    ]


@router.get("/overdue")
def overdue_report(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.client))
        .filter(Invoice.status == InvoiceStatus.OVERDUE)
        .all()
    )
    return [
        {
            "invoice_number": i.invoice_number,
            "client": i.client.name if i.client else "",
            "outstanding": float(i.gross_amount - i.amount_paid),
            "due_date": str(i.due_date),
            "reminder_status": i.reminder_status.value,
        }
        for i in invoices
    ]


@router.get("/revenue-by-client")
def revenue_by_client(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    rows = (
        db.query(Client.name, func.sum(Invoice.gross_amount))
        .join(Invoice)
        .filter(Invoice.status.notin_([InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED]))
        .group_by(Client.name)
        .order_by(func.sum(Invoice.gross_amount).desc())
        .all()
    )
    return [{"client": r[0], "revenue": float(r[1] or 0)} for r in rows]


@router.get("/revenue-by-service")
def revenue_by_service(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    rows = (
        db.query(Service.name, func.sum(InvoiceLineItem.gross_amount))
        .join(InvoiceLineItem, InvoiceLineItem.service_id == Service.id)
        .group_by(Service.name)
        .order_by(func.sum(InvoiceLineItem.gross_amount).desc())
        .all()
    )
    return [{"service": r[0], "revenue": float(r[1] or 0)} for r in rows]


@router.get("/unbilled-work")
def unbilled_work_report(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    items = (
        db.query(WorkItem)
        .options(joinedload(WorkItem.client), joinedload(WorkItem.service))
        .filter(WorkItem.is_billable == True, WorkItem.is_invoiced == False)
        .all()
    )
    result = []
    for w in items:
        amount = float(w.fixed_fee or 0)
        if w.time_spent_hours and w.hourly_rate:
            amount = float(w.time_spent_hours) * float(w.hourly_rate)
        result.append({
            "client": w.client.name if w.client else "",
            "description": w.description,
            "date": str(w.work_date),
            "amount": amount,
        })
    return result


@router.get("/vat-summary")
def vat_summary(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
    year: int = Query(default=None),
):
    year = year or date.today().year
    rows = (
        db.query(InvoiceLineItem.vat_rate, func.sum(InvoiceLineItem.net_amount), func.sum(InvoiceLineItem.vat_amount))
        .join(Invoice)
        .filter(
            extract("year", Invoice.invoice_date) == year,
            Invoice.status.notin_([InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED]),
        )
        .group_by(InvoiceLineItem.vat_rate)
        .all()
    )
    return [{"vat_rate": float(r[0]), "net": float(r[1] or 0), "vat": float(r[2] or 0)} for r in rows]


@router.get("/recurring-forecast")
def recurring_forecast(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    items = db.query(RecurringInvoice).options(joinedload(RecurringInvoice.client)).filter(RecurringInvoice.is_active == True).all()
    return [
        {
            "client": r.client.name if r.client else "",
            "description": r.description,
            "amount": float(r.amount),
            "next_date": str(r.next_invoice_date),
            "interval": r.interval.value,
        }
        for r in items
    ]


@router.get("/export/csv/{report_type}")
def export_csv(
    report_type: str,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    output = io.StringIO()
    writer = csv.writer(output)

    if report_type == "outstanding":
        writer.writerow(["Rechnungsnr.", "Mandant", "Brutto", "Bezahlt", "Offen", "Fällig", "Status"])
        for row in outstanding_invoices(db, _):
            writer.writerow([row["invoice_number"], row["client"], row["gross_amount"], row["amount_paid"], row["outstanding"], row["due_date"], row["status"]])
    elif report_type == "revenue-by-client":
        writer.writerow(["Mandant", "Umsatz"])
        for row in revenue_by_client(db, _):
            writer.writerow([row["client"], row["revenue"]])
    else:
        writer.writerow(["Keine Daten"])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={report_type}.csv"},
    )
