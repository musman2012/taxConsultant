from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import Token, LoginRequest, UserResponse
from app.services.audit import log_action
from app.utils.auth import verify_password, create_access_token, get_current_user

router = APIRouter()


@router.post("/login", response_model=Token)
def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Ungültige E-Mail oder Passwort")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Benutzer deaktiviert")
    token = create_access_token(
        {"sub": str(user.id)},
        timedelta(minutes=settings.access_token_expire_minutes),
    )
    log_action(db, user.id, "login", "user", user.id)
    return Token(access_token=token)


@router.post("/login/json", response_model=Token)
def login_json(data: LoginRequest, db: Annotated[Session, Depends(get_db)]):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Ungültige E-Mail oder Passwort")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Benutzer deaktiviert")
    token = create_access_token(
        {"sub": str(user.id)},
        timedelta(minutes=settings.access_token_expire_minutes),
    )
    log_action(db, user.id, "login", "user", user.id)
    return Token(access_token=token)


@router.get("/me", response_model=UserResponse)
def me(current_user: Annotated[User, Depends(get_current_user)]):
    return current_user
