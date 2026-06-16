from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel

from app.models.recurring import RecurringInterval
from app.schemas.common import BaseSchema


class RecurringInvoiceCreate(BaseModel):
    client_id: int
    description: str
    amount: Decimal
    vat_rate: Decimal = Decimal("19")
    interval: RecurringInterval = RecurringInterval.MONTHLY
    custom_interval_days: int | None = None
    start_date: date
    next_invoice_date: date | None = None
    end_date: date | None = None
    auto_send: bool = False
    is_active: bool = True


class RecurringInvoiceUpdate(BaseModel):
    description: str | None = None
    amount: Decimal | None = None
    vat_rate: Decimal | None = None
    interval: RecurringInterval | None = None
    custom_interval_days: int | None = None
    next_invoice_date: date | None = None
    end_date: date | None = None
    auto_send: bool | None = None
    is_active: bool | None = None


class RecurringInvoiceResponse(BaseSchema):
    id: int
    client_id: int
    client_name: str | None = None
    description: str
    amount: Decimal
    vat_rate: Decimal
    interval: RecurringInterval
    custom_interval_days: int | None
    start_date: date
    next_invoice_date: date
    end_date: date | None
    auto_send: bool
    is_active: bool
    created_at: datetime
