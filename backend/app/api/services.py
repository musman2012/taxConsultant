from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.service import Service
from app.models.user import User
from app.schemas.service import ServiceCreate, ServiceUpdate, ServiceResponse
from app.schemas.common import PaginatedResponse
from app.utils.auth import require_permission

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[ServiceResponse])
def list_services(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("services", "view"))],
    search: str | None = None,
    is_active: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    q = db.query(Service)
    if search:
        q = q.filter(Service.name.ilike(f"%{search}%"))
    if is_active is not None:
        q = q.filter(Service.is_active == is_active)
    total = q.count()
    items = q.order_by(Service.name).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[ServiceResponse.model_validate(s) for s in items],
        total=total, page=page, page_size=page_size,
    )


@router.post("/", response_model=ServiceResponse, status_code=201)
def create_service(
    data: ServiceCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("services"))],
):
    service = Service(**data.model_dump())
    db.add(service)
    db.commit()
    db.refresh(service)
    return service


@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    data: ServiceUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("services"))],
):
    service = db.query(Service).filter(Service.id == service_id).first()
    if not service:
        raise HTTPException(status_code=404, detail="Leistung nicht gefunden")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    db.commit()
    db.refresh(service)
    return service
