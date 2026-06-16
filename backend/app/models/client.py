from __future__ import annotations

import enum
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Enum, Integer, Text, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class ClientType(str, enum.Enum):
    INDIVIDUAL = "individual"
    FREELANCER = "freelancer"
    SMALL_BUSINESS = "small_business"
    GMBH = "gmbh"
    UG = "ug"
    AG = "ag"
    OTHER = "other"


class BillingFrequency(str, enum.Enum):
    ONE_TIME = "one_time"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"


class InvoiceLanguage(str, enum.Enum):
    DE = "de"
    EN = "en"


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    client_code: Mapped[Optional[str]] = mapped_column(String(20), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    billing_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tax_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    vat_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    client_type: Mapped[ClientType] = mapped_column(Enum(ClientType), default=ClientType.SMALL_BUSINESS)
    default_payment_terms: Mapped[int] = mapped_column(Integer, default=14)
    default_language: Mapped[InvoiceLanguage] = mapped_column(
        Enum(InvoiceLanguage), default=InvoiceLanguage.DE
    )
    billing_frequency: Mapped[BillingFrequency] = mapped_column(
        Enum(BillingFrequency), default=BillingFrequency.ONE_TIME
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    internal_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    invoices = relationship("Invoice", back_populates="client")
    work_items = relationship("WorkItem", back_populates="client")
    recurring_invoices = relationship("RecurringInvoice", back_populates="client")
