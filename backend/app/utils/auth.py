from __future__ import annotations

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.user import User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

ROLE_PERMISSIONS = {
    UserRole.ADMIN: {"manage_users", "manage_settings", "invoices", "payments", "reports", "clients", "services", "work_items", "reminders"},
    UserRole.STAFF: {"invoices", "clients", "services", "work_items", "reports"},
    UserRole.BILLING: {"invoices_send", "payments", "reminders", "clients", "reports"},
    UserRole.READONLY: {"view"},
}


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Ungültige Anmeldedaten",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        user_id: int | None = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.id == int(user_id)).first()
    if user is None or not user.is_active:
        raise credentials_exception
    return user


def require_permission(*permissions: str):
    def checker(current_user: Annotated[User, Depends(get_current_user)]) -> User:
        user_perms = ROLE_PERMISSIONS.get(current_user.role, set())
        if current_user.role == UserRole.ADMIN:
            return current_user
        if "view" in permissions and current_user.role == UserRole.READONLY:
            return current_user
        if not any(p in user_perms for p in permissions):
            raise HTTPException(status_code=403, detail="Keine Berechtigung")
        return current_user

    return checker
