from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.work_item import WorkItem
from app.models.invoice import Invoice, InvoiceLineItem, InvoiceStatus
from app.models.user import User
from app.schemas.work_item import WorkItemCreate, WorkItemUpdate, WorkItemResponse, ConvertWorkItemsRequest
from app.schemas.invoice import InvoiceResponse, LineItemResponse
from app.schemas.common import PaginatedResponse
from app.services.invoice_calc import recalc_invoice_totals
from app.utils.auth import require_permission
from datetime import timedelta

router = APIRouter()


def _work_amount(w: WorkItem) -> Decimal:
    if w.fixed_fee:
        return Decimal(str(w.fixed_fee))
    if w.time_spent_hours and w.hourly_rate:
        return Decimal(str(w.time_spent_hours)) * Decimal(str(w.hourly_rate))
    return Decimal("0")


def _to_response(w: WorkItem) -> WorkItemResponse:
    resp = WorkItemResponse.model_validate(w)
    resp.client_name = w.client.name if w.client else None
    resp.service_name = w.service.name if w.service else None
    resp.staff_name = w.staff_member.full_name if w.staff_member else None
    resp.amount = _work_amount(w)
    return resp


@router.get("/", response_model=PaginatedResponse[WorkItemResponse])
def list_work_items(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("work_items", "view"))],
    client_id: int | None = None,
    staff_member_id: int | None = None,
    is_billable: bool | None = None,
    is_invoiced: bool | None = None,
    month: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    q = db.query(WorkItem).options(
        joinedload(WorkItem.client), joinedload(WorkItem.service), joinedload(WorkItem.staff_member)
    )
    if client_id:
        q = q.filter(WorkItem.client_id == client_id)
    if staff_member_id:
        q = q.filter(WorkItem.staff_member_id == staff_member_id)
    if is_billable is not None:
        q = q.filter(WorkItem.is_billable == is_billable)
    if is_invoiced is not None:
        q = q.filter(WorkItem.is_invoiced == is_invoiced)
    if month:
        year, mon = map(int, month.split("-"))
        start = date(year, mon, 1)
        end = date(year + 1, 1, 1) if mon == 12 else date(year, mon + 1, 1)
        q = q.filter(WorkItem.work_date >= start, WorkItem.work_date < end)
    total = q.count()
    items = q.order_by(WorkItem.work_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[_to_response(w) for w in items],
        total=total, page=page, page_size=page_size,
    )


@router.post("/", response_model=WorkItemResponse, status_code=201)
def create_work_item(
    data: WorkItemCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("work_items"))],
):
    payload = data.model_dump()
    if not payload.get("staff_member_id"):
        payload["staff_member_id"] = current_user.id
    w = WorkItem(**payload)
    db.add(w)
    db.commit()
    w = db.query(WorkItem).options(joinedload(WorkItem.client), joinedload(WorkItem.service), joinedload(WorkItem.staff_member)).get(w.id)
    return _to_response(w)


@router.put("/{item_id}", response_model=WorkItemResponse)
def update_work_item(
    item_id: int,
    data: WorkItemUpdate,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("work_items"))],
):
    w = db.query(WorkItem).options(joinedload(WorkItem.client), joinedload(WorkItem.service), joinedload(WorkItem.staff_member)).filter(WorkItem.id == item_id).first()
    if not w:
        raise HTTPException(status_code=404, detail="Arbeitsposten nicht gefunden")
    if w.is_invoiced:
        raise HTTPException(status_code=400, detail="Bereits abgerechnet")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(w, field, value)
    db.commit()
    return _to_response(w)


@router.post("/convert-to-invoice", response_model=InvoiceResponse, status_code=201)
def convert_to_invoice(
    data: ConvertWorkItemsRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    items = (
        db.query(WorkItem)
        .options(joinedload(WorkItem.client), joinedload(WorkItem.service))
        .filter(WorkItem.id.in_(data.work_item_ids), WorkItem.is_invoiced == False, WorkItem.is_billable == True)
        .all()
    )
    if not items:
        raise HTTPException(status_code=400, detail="Keine abrechenbaren Arbeitsposten gefunden")
    client = items[0].client
    invoice = Invoice(
        client_id=data.client_id,
        invoice_date=date.today(),
        due_date=date.today() + timedelta(days=client.default_payment_terms),
        billing_address=client.billing_address,
        payment_terms=client.default_payment_terms,
        language=client.default_language.value,
        status=InvoiceStatus.DRAFT,
        created_by_id=current_user.id,
    )
    for i, w in enumerate(items):
        amount = _work_amount(w)
        desc = w.description
        if w.service:
            desc = f"{w.service.name}: {desc}"
        line = InvoiceLineItem(
            description=desc, quantity=1, unit_price=amount,
            vat_rate=w.service.vat_rate if w.service else Decimal("19"),
            work_item_id=w.id, position=i,
        )
        invoice.line_items.append(line)
        w.is_invoiced = True
    recalc_invoice_totals(invoice)
    db.add(invoice)
    db.flush()
    for w in items:
        w.invoice_id = invoice.id
    db.commit()
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).get(invoice.id)
    resp = InvoiceResponse.model_validate(inv)
    resp.client_name = inv.client.name
    resp.line_items = [LineItemResponse.model_validate(li) for li in inv.line_items]
    return resp
