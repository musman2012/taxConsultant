from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.settings import BusinessSettings


def get_or_create_settings(db: Session) -> BusinessSettings:
    settings = db.query(BusinessSettings).first()
    if not settings:
        settings = BusinessSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def generate_invoice_number(db: Session, client: Client | None = None) -> str:
    settings = get_or_create_settings(db)
    current_year = date.today().year

    if settings.invoice_number_year != current_year:
        settings.invoice_number_year = current_year
        settings.invoice_number_counter = 0

    settings.invoice_number_counter += 1
    counter = settings.invoice_number_counter

    fmt = settings.invoice_number_format
    number = fmt.format(
        YEAR=current_year,
        NUMBER=counter,
        CLIENTCODE=client.client_code if client and client.client_code else "XX",
    )
    db.commit()
    return number
