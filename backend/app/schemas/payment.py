from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel

from app.models.payment import PaymentMethod
from app.schemas.common import BaseSchema


class PaymentCreate(BaseModel):
    invoice_id: int
    payment_date: date | None = None
    amount: Decimal
    payment_method: PaymentMethod = PaymentMethod.BANK_TRANSFER
    reference: str | None = None
    notes: str | None = None


class PaymentUpdate(BaseModel):
    payment_date: date | None = None
    amount: Decimal | None = None
    payment_method: PaymentMethod | None = None
    reference: str | None = None
    notes: str | None = None


class PaymentResponse(BaseSchema):
    id: int
    invoice_id: int
    invoice_number: str | None = None
    client_name: str | None = None
    payment_date: date
    amount: Decimal
    payment_method: PaymentMethod
    reference: str | None
    notes: str | None
    created_at: datetime
