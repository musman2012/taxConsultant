from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr

from app.models.client import ClientType, BillingFrequency, InvoiceLanguage
from app.schemas.common import BaseSchema


class ClientCreate(BaseModel):
    client_code: str | None = None
    name: str
    contact_person: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    billing_address: str | None = None
    tax_number: str | None = None
    vat_id: str | None = None
    client_type: ClientType = ClientType.SMALL_BUSINESS
    default_payment_terms: int = 14
    default_language: InvoiceLanguage = InvoiceLanguage.DE
    billing_frequency: BillingFrequency = BillingFrequency.ONE_TIME
    is_active: bool = True
    internal_notes: str | None = None


class ClientUpdate(BaseModel):
    client_code: str | None = None
    name: str | None = None
    contact_person: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    billing_address: str | None = None
    tax_number: str | None = None
    vat_id: str | None = None
    client_type: ClientType | None = None
    default_payment_terms: int | None = None
    default_language: InvoiceLanguage | None = None
    billing_frequency: BillingFrequency | None = None
    is_active: bool | None = None
    internal_notes: str | None = None


class ClientResponse(BaseSchema):
    id: int
    client_code: str | None
    name: str
    contact_person: str | None
    email: str | None
    phone: str | None
    billing_address: str | None
    tax_number: str | None
    vat_id: str | None
    client_type: ClientType
    default_payment_terms: int
    default_language: InvoiceLanguage
    billing_frequency: BillingFrequency
    is_active: bool
    internal_notes: str | None
    created_at: datetime
    outstanding_balance: float | None = None
