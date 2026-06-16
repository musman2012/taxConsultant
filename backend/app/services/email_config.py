from __future__ import annotations

from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models.settings import BusinessSettings
from app.services.invoice_number import get_or_create_settings


def resolve_sender_email(biz: BusinessSettings | None = None) -> str:
    """
    Microsoft 365 / Exchange require the From address to match the authenticated
    SMTP mailbox (or a configured Send-As alias). Prefer SMTP_USER over UI settings.
    """
    auth_email = (app_settings.smtp_user or "").strip()
    if auth_email:
        return auth_email
    if biz and biz.email_sender_address:
        return biz.email_sender_address.strip()
    if app_settings.smtp_from:
        return app_settings.smtp_from.strip()
    return ""


def format_from_header(biz: BusinessSettings) -> str:
    email = resolve_sender_email(biz)
    if not email:
        return ""
    display = (biz.email_sender_name or biz.consultancy_name or "").strip()
    if display:
        return f"{display} <{email}>"
    return email


def sync_sender_from_smtp(db: Session) -> None:
    """Align stored sender address with SMTP_USER so Settings UI matches reality."""
    smtp_user = (app_settings.smtp_user or "").strip()
    if not smtp_user:
        return
    biz = get_or_create_settings(db)
    if biz.email_sender_address != smtp_user:
        biz.email_sender_address = smtp_user
        db.commit()
