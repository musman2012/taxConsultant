from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel

from app.models.invoice import InvoiceStatus, ReminderStatus
from app.schemas.common import BaseSchema


class LineItemCreate(BaseModel):
    service_id: int | None = None
    work_item_id: int | None = None
    description: str
    quantity: Decimal = Decimal("1")
    unit_price: Decimal
    vat_rate: Decimal = Decimal("19")
    position: int = 0


class InvoiceCreate(BaseModel):
    client_id: int
    invoice_date: date | None = None
    due_date: date | None = None
    billing_address: str | None = None
    payment_terms: int | None = None
    bank_details: str | None = None
    notes: str | None = None
    language: str = "de"
    line_items: list[LineItemCreate]


class InvoiceUpdate(BaseModel):
    invoice_date: date | None = None
    due_date: date | None = None
    billing_address: str | None = None
    payment_terms: int | None = None
    bank_details: str | None = None
    notes: str | None = None
    language: str | None = None
    line_items: list[LineItemCreate] | None = None


class LineItemResponse(BaseSchema):
    id: int
    service_id: int | None
    work_item_id: int | None
    description: str
    quantity: Decimal
    unit_price: Decimal
    vat_rate: Decimal
    net_amount: Decimal
    vat_amount: Decimal
    gross_amount: Decimal
    position: int


class InvoiceResponse(BaseSchema):
    id: int
    invoice_number: str | None
    invoice_date: date
    due_date: date
    client_id: int
    client_name: str | None = None
    billing_address: str | None
    payment_terms: int
    bank_details: str | None
    notes: str | None
    status: InvoiceStatus
    net_amount: Decimal
    vat_amount: Decimal
    gross_amount: Decimal
    amount_paid: Decimal
    language: str
    is_credit_note: bool
    credit_note_for_id: int | None
    reminder_status: ReminderStatus
    reminder_paused: bool
    created_at: datetime
    sent_at: datetime | None
    line_items: list[LineItemResponse] = []


class SendInvoiceRequest(BaseModel):
    cc: str | None = None
    bcc: str | None = None


class ReminderRequest(BaseModel):
    level: str  # first, second, final
    cc: str | None = None
    bcc: str | None = None
