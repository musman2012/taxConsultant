from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import func, extract
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.client import Client
from app.models.invoice import Invoice, InvoiceStatus
from app.models.payment import Payment
from app.models.recurring import RecurringInvoice
from app.models.work_item import WorkItem
from app.models.user import User
from app.schemas.dashboard import DashboardResponse, DashboardStats, TopClient, LatePayer
from app.utils.auth import require_permission

router = APIRouter()


@router.get("/", response_model=DashboardResponse)
def get_dashboard(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reports", "view"))],
):
    today = date.today()
    month_start = date(today.year, today.month, 1)

    invoiced = db.query(func.coalesce(func.sum(Invoice.gross_amount), 0)).filter(
        Invoice.invoice_date >= month_start,
        Invoice.status.notin_([InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED]),
    ).scalar() or 0

    paid = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
        Payment.payment_date >= month_start,
    ).scalar() or 0

    overdue_amount = db.query(func.coalesce(func.sum(Invoice.gross_amount - Invoice.amount_paid), 0)).filter(
        Invoice.status == InvoiceStatus.OVERDUE,
    ).scalar() or 0

    unpaid_count = db.query(Invoice).filter(
        Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE])
    ).count()

    overdue_count = db.query(Invoice).filter(Invoice.status == InvoiceStatus.OVERDUE).count()

    unbilled = db.query(WorkItem).filter(WorkItem.is_billable == True, WorkItem.is_invoiced == False).all()
    unbilled_amount = Decimal("0")
    for w in unbilled:
        if w.fixed_fee:
            unbilled_amount += Decimal(str(w.fixed_fee))
        elif w.time_spent_hours and w.hourly_rate:
            unbilled_amount += Decimal(str(w.time_spent_hours)) * Decimal(str(w.hourly_rate))

    upcoming = db.query(RecurringInvoice).options(joinedload(RecurringInvoice.client)).filter(
        RecurringInvoice.is_active == True
    ).order_by(RecurringInvoice.next_invoice_date).limit(5).all()

    top_clients_raw = (
        db.query(Client.id, Client.name, func.sum(Invoice.gross_amount).label("revenue"))
        .join(Invoice)
        .filter(Invoice.status.notin_([InvoiceStatus.DRAFT, InvoiceStatus.CANCELLED]))
        .group_by(Client.id, Client.name)
        .order_by(func.sum(Invoice.gross_amount).desc())
        .limit(5)
        .all()
    )

    late_payers_raw = (
        db.query(Client.id, Client.name, func.count(Invoice.id).label("cnt"))
        .join(Invoice)
        .filter(Invoice.status == InvoiceStatus.OVERDUE)
        .group_by(Client.id, Client.name)
        .order_by(func.count(Invoice.id).desc())
        .limit(5)
        .all()
    )

    return DashboardResponse(
        stats=DashboardStats(
            invoiced_this_month=Decimal(str(invoiced)),
            paid_this_month=Decimal(str(paid)),
            overdue_amount=Decimal(str(overdue_amount)),
            unpaid_invoices_count=unpaid_count,
            overdue_invoices_count=overdue_count,
            unbilled_work_amount=unbilled_amount,
            unbilled_work_count=len(unbilled),
            upcoming_recurring_count=len(upcoming),
        ),
        top_clients=[TopClient(client_id=r[0], client_name=r[1], revenue=Decimal(str(r[2]))) for r in top_clients_raw],
        late_payers=[LatePayer(client_id=r[0], client_name=r[1], overdue_count=r[2]) for r in late_payers_raw],
        upcoming_recurring=[
            {"id": r.id, "client_name": r.client.name if r.client else "", "next_date": str(r.next_invoice_date), "amount": float(r.amount)}
            for r in upcoming
        ],
    )
