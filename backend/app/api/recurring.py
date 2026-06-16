from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.recurring import RecurringInvoice
from app.models.user import User
from app.schemas.recurring import RecurringInvoiceCreate, RecurringInvoiceUpdate, RecurringInvoiceResponse
from app.schemas.common import PaginatedResponse
from app.utils.auth import require_permission

router = APIRouter()


@router.get("/", response_model=PaginatedResponse[RecurringInvoiceResponse])
def list_recurring(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices", "view"))],
    is_active: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    q = db.query(RecurringInvoice).options(joinedload(RecurringInvoice.client))
    if is_active is not None:
        q = q.filter(RecurringInvoice.is_active == is_active)
    total = q.count()
    items = q.order_by(RecurringInvoice.next_invoice_date).offset((page - 1) * page_size).limit(page_size).all()
    result = []
    for r in items:
        resp = RecurringInvoiceResponse.model_validate(r)
        resp.client_name = r.client.name if r.client else None
        result.append(resp)
    return PaginatedResponse(items=result, total=total, page=page, page_size=page_size)


@router.post("/", response_model=RecurringInvoiceResponse, status_code=201)
def create_recurring(
    data: RecurringInvoiceCreate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices"))],
):
    payload = data.model_dump()
    if not payload.get("next_invoice_date"):
        payload["next_invoice_date"] = payload["start_date"]
    rec = RecurringInvoice(**payload)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    rec = db.query(RecurringInvoice).options(joinedload(RecurringInvoice.client)).get(rec.id)
    resp = RecurringInvoiceResponse.model_validate(rec)
    resp.client_name = rec.client.name if rec.client else None
    return resp


@router.put("/{rec_id}", response_model=RecurringInvoiceResponse)
def update_recurring(
    rec_id: int,
    data: RecurringInvoiceUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices"))],
):
    rec = db.query(RecurringInvoice).options(joinedload(RecurringInvoice.client)).filter(RecurringInvoice.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Wiederkehrende Rechnung nicht gefunden")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(rec, field, value)
    db.commit()
    resp = RecurringInvoiceResponse.model_validate(rec)
    resp.client_name = rec.client.name if rec.client else None
    return resp
