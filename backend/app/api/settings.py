from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.database import get_db
from app.models.user import User
from app.schemas.settings import SettingsUpdate, SettingsResponse
from app.services.audit import log_action
from app.services.invoice_number import get_or_create_settings
from app.utils.auth import require_permission

router = APIRouter()


@router.get("/", response_model=SettingsResponse)
def get_settings(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("manage_settings", "view"))],
):
    return get_or_create_settings(db)


@router.put("/", response_model=SettingsResponse)
def update_settings(
    data: SettingsUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("manage_settings"))],
):
    settings = get_or_create_settings(db)
    payload = data.model_dump(exclude_unset=True)
    smtp_user = (app_settings.smtp_user or "").strip()
    if smtp_user and payload.get("email_sender_address"):
        if payload["email_sender_address"].strip().lower() != smtp_user.lower():
            raise HTTPException(
                status_code=400,
                detail=f"Absender-E-Mail muss mit SMTP_USER übereinstimmen ({smtp_user})",
            )
    for field, value in payload.items():
        setattr(settings, field, value)
    db.commit()
    db.refresh(settings)
    log_action(db, current_user.id, "settings_changed", "settings", settings.id)
    return settings
