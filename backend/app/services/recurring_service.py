from __future__ import annotations

import json
from datetime import date
from dateutil.relativedelta import relativedelta

from sqlalchemy.orm import Session

from app.models.invoice import Invoice, InvoiceLineItem, InvoiceStatus
from app.models.recurring import RecurringInvoice, RecurringInterval
from app.services.invoice_calc import recalc_invoice_totals
from app.services.invoice_number import generate_invoice_number, get_or_create_settings
from app.models.email_log import EmailType


def _next_date(current: date, interval: RecurringInterval, custom_days: int | None) -> date:
    if interval == RecurringInterval.MONTHLY:
        return current + relativedelta(months=1)
    if interval == RecurringInterval.QUARTERLY:
        return current + relativedelta(months=3)
    if interval == RecurringInterval.YEARLY:
        return current + relativedelta(years=1)
    return current + relativedelta(days=custom_days or 30)


def process_recurring_invoices(db: Session) -> list[Invoice]:
    today = date.today()
    created = []
    recurring = (
        db.query(RecurringInvoice)
        .filter(RecurringInvoice.is_active == True, RecurringInvoice.next_invoice_date <= today)
        .all()
    )

    biz = get_or_create_settings(db)

    for rec in recurring:
        if rec.end_date and rec.next_invoice_date > rec.end_date:
            rec.is_active = False
            continue

        client = rec.client
        invoice = Invoice(
            client_id=rec.client_id,
            invoice_number=generate_invoice_number(db, client),
            invoice_date=today,
            due_date=today + relativedelta(days=client.default_payment_terms),
            billing_address=client.billing_address,
            payment_terms=client.default_payment_terms,
            bank_details=f"IBAN: {biz.iban}" if biz.iban else None,
            status=InvoiceStatus.SENT,
            language=client.default_language.value,
        )

        line = InvoiceLineItem(
            description=rec.description,
            quantity=1,
            unit_price=rec.amount,
            vat_rate=rec.vat_rate,
            position=0,
        )
        invoice.line_items.append(line)
        recalc_invoice_totals(invoice)
        db.add(invoice)
        db.flush()

        if rec.auto_send:
            import asyncio
            from app.services.email_service import send_invoice_email
            asyncio.run(send_invoice_email(db, invoice, EmailType.INVOICE))

        rec.next_invoice_date = _next_date(rec.next_invoice_date, rec.interval, rec.custom_interval_days)
        created.append(invoice)

    db.commit()
    return created
