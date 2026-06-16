from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.common import BaseSchema


class SettingsUpdate(BaseModel):
    consultancy_name: str | None = None
    address: str | None = None
    tax_number: str | None = None
    vat_id: str | None = None
    bank_name: str | None = None
    iban: str | None = None
    bic: str | None = None
    default_vat_rate: Decimal | None = None
    default_payment_terms: int | None = None
    invoice_number_format: str | None = None
    email_sender_name: str | None = None
    email_sender_address: str | None = None
    default_invoice_footer: str | None = None
    default_language: str | None = None
    auto_send_reminders: bool | None = None


class SettingsResponse(BaseSchema):
    id: int
    consultancy_name: str
    address: str | None
    tax_number: str | None
    vat_id: str | None
    bank_name: str | None
    iban: str | None
    bic: str | None
    logo_path: str | None
    default_vat_rate: Decimal
    default_payment_terms: int
    invoice_number_format: str
    email_sender_name: str | None
    email_sender_address: str | None
    default_invoice_footer: str | None
    default_language: str
    auto_send_reminders: bool
    updated_at: datetime
