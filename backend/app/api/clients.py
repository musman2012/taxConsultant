from __future__ import annotations

from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.client import Client, ClientType
from app.models.invoice import Invoice, InvoiceStatus
from app.models.user import User
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.audit import log_action
from app.utils.auth import require_permission

router = APIRouter()


def _outstanding(db: Session, client_id: int) -> float:
    result = (
        db.query(func.coalesce(func.sum(Invoice.gross_amount - Invoice.amount_paid), 0))
        .filter(
            Invoice.client_id == client_id,
            Invoice.status.in_([
                InvoiceStatus.SENT, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE
            ]),
        )
        .scalar()
    )
    return float(result or 0)


@router.get("/", response_model=PaginatedResponse[ClientResponse])
def list_clients(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("clients", "view"))],
    search: str | None = None,
    is_active: bool | None = None,
    client_type: ClientType | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    q = db.query(Client)
    if search:
        q = q.filter(Client.name.ilike(f"%{search}%"))
    if is_active is not None:
        q = q.filter(Client.is_active == is_active)
    if client_type:
        q = q.filter(Client.client_type == client_type)
    total = q.count()
    clients = q.order_by(Client.name).offset((page - 1) * page_size).limit(page_size).all()
    items = []
    for c in clients:
        resp = ClientResponse.model_validate(c)
        resp.outstanding_balance = _outstanding(db, c.id)
        items.append(resp)
    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("clients", "view"))],
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Mandant nicht gefunden")
    resp = ClientResponse.model_validate(client)
    resp.outstanding_balance = _outstanding(db, client.id)
    return resp


@router.post("/", response_model=ClientResponse, status_code=201)
def create_client(
    data: ClientCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("clients"))],
):
    client = Client(**data.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    log_action(db, current_user.id, "client_created", "client", client.id, new_value={"name": client.name})
    resp = ClientResponse.model_validate(client)
    resp.outstanding_balance = 0
    return resp


@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    data: ClientUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("clients"))],
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Mandant nicht gefunden")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    db.commit()
    db.refresh(client)
    log_action(db, current_user.id, "client_updated", "client", client.id)
    resp = ClientResponse.model_validate(client)
    resp.outstanding_balance = _outstanding(db, client.id)
    return resp


@router.post("/{client_id}/archive", response_model=MessageResponse)
def archive_client(
    client_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("clients"))],
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Mandant nicht gefunden")
    client.is_active = False
    db.commit()
    log_action(db, current_user.id, "client_archived", "client", client.id)
    return MessageResponse(message="Mandant archiviert")
