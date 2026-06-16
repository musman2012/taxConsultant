from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, Text, Numeric, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class BusinessSettings(Base):
    __tablename__ = "business_settings"

    id: Mapped[int] = mapped_column(primary_key=True)
    consultancy_name: Mapped[str] = mapped_column(String(255), default="Steuerberatung")
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tax_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    vat_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    bank_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    iban: Mapped[Optional[str]] = mapped_column(String(34), nullable=True)
    bic: Mapped[Optional[str]] = mapped_column(String(11), nullable=True)
    logo_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    default_vat_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=19)
    default_payment_terms: Mapped[int] = mapped_column(Integer, default=14)
    invoice_number_format: Mapped[str] = mapped_column(
        String(50), default="{YEAR}-{NUMBER:04d}"
    )
    invoice_number_counter: Mapped[int] = mapped_column(Integer, default=0)
    invoice_number_year: Mapped[int] = mapped_column(Integer, default=2026)
    email_sender_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_sender_address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    default_invoice_footer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    default_language: Mapped[str] = mapped_column(String(5), default="de")
    auto_send_reminders: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
