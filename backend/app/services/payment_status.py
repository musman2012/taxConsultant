from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.invoice import Invoice, InvoiceStatus


def update_invoice_payment_status(db: Session, invoice: Invoice) -> Invoice:
    total_paid = sum(Decimal(str(p.amount)) for p in invoice.payments)
    invoice.amount_paid = total_paid
    gross = Decimal(str(invoice.gross_amount))

    if invoice.status == InvoiceStatus.CANCELLED or invoice.status == InvoiceStatus.REFUNDED:
        db.commit()
        return invoice

    if total_paid >= gross and gross > 0:
        invoice.status = InvoiceStatus.PAID
    elif total_paid > 0:
        invoice.status = InvoiceStatus.PARTIALLY_PAID
    elif invoice.status in (InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE):
        if invoice.due_date < date.today():
            invoice.status = InvoiceStatus.OVERDUE
        elif invoice.status == InvoiceStatus.OVERDUE:
            invoice.status = InvoiceStatus.SENT

    db.commit()
    db.refresh(invoice)
    return invoice


def mark_overdue_invoices(db: Session) -> int:
    today = date.today()
    count = 0
    invoices = (
        db.query(Invoice)
        .filter(
            Invoice.due_date < today,
            Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID]),
        )
        .all()
    )
    for inv in invoices:
        inv.status = InvoiceStatus.OVERDUE
        count += 1
    db.commit()
    return count
