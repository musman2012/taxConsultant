from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.invoice import Invoice
from app.models.payment import Payment
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentUpdate, PaymentResponse
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.audit import log_action
from app.services.payment_status import update_invoice_payment_status
from app.utils.auth import require_permission

router = APIRouter()


def _to_response(p: Payment) -> PaymentResponse:
    resp = PaymentResponse.model_validate(p)
    if p.invoice:
        resp.invoice_number = p.invoice.invoice_number
        resp.client_name = p.invoice.client.name if p.invoice.client else None
    return resp


@router.get("/", response_model=PaginatedResponse[PaymentResponse])
def list_payments(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("payments", "view"))],
    client_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    q = db.query(Payment).options(joinedload(Payment.invoice).joinedload(Invoice.client))
    if client_id:
        q = q.join(Invoice).filter(Invoice.client_id == client_id)
    if date_from:
        q = q.filter(Payment.payment_date >= date_from)
    if date_to:
        q = q.filter(Payment.payment_date <= date_to)
    total = q.count()
    payments = q.order_by(Payment.payment_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[_to_response(p) for p in payments],
        total=total, page=page, page_size=page_size,
    )


@router.post("/", response_model=PaymentResponse, status_code=201)
def create_payment(
    data: PaymentCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("payments"))],
):
    invoice = db.query(Invoice).options(joinedload(Invoice.payments), joinedload(Invoice.client)).filter(Invoice.id == data.invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    payment = Payment(**data.model_dump(), recorded_by_id=current_user.id)
    db.add(payment)
    db.flush()
    invoice.payments.append(payment)
    update_invoice_payment_status(db, invoice)
    log_action(db, current_user.id, "payment_recorded", "payment", payment.id, new_value={"amount": str(data.amount)})
    db.refresh(payment)
    return _to_response(payment)


@router.put("/{payment_id}", response_model=PaymentResponse)
def update_payment(
    payment_id: int,
    data: PaymentUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("payments"))],
):
    payment = db.query(Payment).options(joinedload(Payment.invoice).joinedload(Invoice.client), joinedload(Payment.invoice).joinedload(Invoice.payments)).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Zahlung nicht gefunden")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(payment, field, value)
    db.flush()
    update_invoice_payment_status(db, payment.invoice)
    log_action(db, current_user.id, "payment_edited", "payment", payment.id)
    return _to_response(payment)


@router.delete("/{payment_id}", response_model=MessageResponse)
def delete_payment(
    payment_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("payments"))],
):
    payment = db.query(Payment).options(joinedload(Payment.invoice).joinedload(Invoice.payments)).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Zahlung nicht gefunden")
    invoice = payment.invoice
    db.delete(payment)
    db.flush()
    update_invoice_payment_status(db, invoice)
    log_action(db, current_user.id, "payment_deleted", "payment", payment_id)
    return MessageResponse(message="Zahlung gelöscht")
