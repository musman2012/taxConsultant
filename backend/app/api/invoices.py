from __future__ import annotations

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.client import Client
from app.models.invoice import Invoice, InvoiceLineItem, InvoiceStatus, ReminderStatus
from app.models.user import User
from app.models.email_log import EmailType, EmailStatus
from app.schemas.invoice import (
    InvoiceCreate, InvoiceUpdate, InvoiceResponse, LineItemResponse,
    SendInvoiceRequest, ReminderRequest,
)
from app.schemas.common import MessageResponse, PaginatedResponse
from app.services.audit import log_action
from app.services.invoice_calc import recalc_invoice_totals
from app.services.invoice_number import generate_invoice_number, get_or_create_settings
from app.services.pdf_generator import generate_invoice_pdf
from app.config import settings as app_settings
from app.services.email_service import send_invoice_email
from app.utils.auth import require_permission

router = APIRouter()


def _load_invoice(db: Session, invoice_id: int) -> Invoice | None:
    return (
        db.query(Invoice)
        .options(joinedload(Invoice.client), joinedload(Invoice.line_items))
        .filter(Invoice.id == invoice_id)
        .first()
    )


def _to_response(inv: Invoice) -> InvoiceResponse:
    resp = InvoiceResponse.model_validate(inv)
    resp.client_name = inv.client.name if inv.client else None
    resp.line_items = [LineItemResponse.model_validate(li) for li in inv.line_items]
    return resp


@router.get("/", response_model=PaginatedResponse[InvoiceResponse])
def list_invoices(
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices", "view"))],
    search: str | None = None,
    status: InvoiceStatus | None = None,
    client_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    amount_min: float | None = None,
    amount_max: float | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    q = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items))
    if search:
        q = q.filter(Invoice.invoice_number.ilike(f"%{search}%"))
    if status:
        q = q.filter(Invoice.status == status)
    if client_id:
        q = q.filter(Invoice.client_id == client_id)
    if date_from:
        q = q.filter(Invoice.invoice_date >= date_from)
    if date_to:
        q = q.filter(Invoice.invoice_date <= date_to)
    if amount_min is not None:
        q = q.filter(Invoice.gross_amount >= amount_min)
    if amount_max is not None:
        q = q.filter(Invoice.gross_amount <= amount_max)
    total = q.count()
    invoices = q.order_by(Invoice.invoice_date.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return PaginatedResponse(
        items=[_to_response(i) for i in invoices],
        total=total, page=page, page_size=page_size,
    )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
def get_invoice(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices", "view"))],
):
    inv = (
        db.query(Invoice)
        .options(joinedload(Invoice.client), joinedload(Invoice.line_items))
        .filter(Invoice.id == invoice_id)
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    return _to_response(inv)


@router.post("/", response_model=InvoiceResponse, status_code=201)
def create_invoice(
    data: InvoiceCreate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    client = db.query(Client).filter(Client.id == data.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Mandant nicht gefunden")
    biz = get_or_create_settings(db)
    inv_date = data.invoice_date or date.today()
    terms = data.payment_terms or client.default_payment_terms
    due = data.due_date or (inv_date + timedelta(days=terms))

    invoice = Invoice(
        client_id=data.client_id,
        invoice_date=inv_date,
        due_date=due,
        billing_address=data.billing_address or client.billing_address,
        payment_terms=terms,
        bank_details=data.bank_details or (f"IBAN: {biz.iban}" if biz.iban else None),
        notes=data.notes,
        language=data.language or client.default_language.value,
        status=InvoiceStatus.DRAFT,
        created_by_id=current_user.id,
    )
    for i, li in enumerate(data.line_items):
        line_data = li.model_dump()
        line_data["position"] = i
        invoice.line_items.append(InvoiceLineItem(**line_data))
    recalc_invoice_totals(invoice)
    db.add(invoice)
    db.commit()
    db.refresh(invoice)
    log_action(db, current_user.id, "invoice_created", "invoice", invoice.id)
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).get(invoice.id)
    return _to_response(inv)


@router.put("/{invoice_id}", response_model=InvoiceResponse)
def update_invoice(
    invoice_id: int,
    data: InvoiceUpdate,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    inv = db.query(Invoice).options(joinedload(Invoice.line_items), joinedload(Invoice.client)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    if inv.status not in (InvoiceStatus.DRAFT,):
        raise HTTPException(status_code=400, detail="Nur Entwürfe können bearbeitet werden")
    for field in ("invoice_date", "due_date", "billing_address", "payment_terms", "bank_details", "notes", "language"):
        val = getattr(data, field, None)
        if val is not None:
            setattr(inv, field, val)
    if data.line_items is not None:
        inv.line_items.clear()
        for i, li in enumerate(data.line_items):
            line_data = li.model_dump()
            line_data["position"] = i
            inv.line_items.append(InvoiceLineItem(**line_data))
    recalc_invoice_totals(inv)
    db.commit()
    log_action(db, current_user.id, "invoice_edited", "invoice", inv.id)
    return _to_response(inv)


@router.post("/{invoice_id}/finalize", response_model=InvoiceResponse)
def finalize_invoice(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    if inv.invoice_number:
        raise HTTPException(status_code=400, detail="Rechnung bereits finalisiert")
    inv.invoice_number = generate_invoice_number(db, inv.client)
    inv.status = InvoiceStatus.SENT
    inv.sent_at = datetime.utcnow()
    db.commit()
    log_action(db, current_user.id, "invoice_finalized", "invoice", inv.id)
    return _to_response(inv)


@router.post("/{invoice_id}/send", response_model=MessageResponse)
async def send_invoice(
    invoice_id: int,
    data: SendInvoiceRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices_send", "invoices"))],
):
    inv = _load_invoice(db, invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    if not inv.client:
        raise HTTPException(status_code=400, detail="Rechnung hat keinen Mandanten")
    if not inv.client.email:
        raise HTTPException(status_code=400, detail="Mandant hat keine E-Mail-Adresse")
    if not inv.line_items:
        raise HTTPException(status_code=400, detail="Rechnung hat keine Positionen")

    if not inv.invoice_number:
        inv.invoice_number = generate_invoice_number(db, inv.client)
        inv.status = InvoiceStatus.SENT
        inv.sent_at = datetime.utcnow()
        db.commit()
        inv = _load_invoice(db, invoice_id)
        if not inv:
            raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")

    email_log = await send_invoice_email(db, inv, EmailType.INVOICE, data.cc, data.bcc, current_user.id)
    if email_log.status == EmailStatus.FAILED:
        raise HTTPException(
            status_code=400,
            detail=email_log.error_message or "E-Mail konnte nicht gesendet werden",
        )

    log_action(db, current_user.id, "invoice_sent", "invoice", inv.id)
    if not app_settings.smtp_host or email_log.error_message == "SMTP_NOT_CONFIGURED":
        return MessageResponse(
            message="Rechnung als gesendet markiert. SMTP ist nicht konfiguriert – keine E-Mail versendet."
        )
    return MessageResponse(message=f"Rechnung an {inv.client.email} gesendet")


@router.get("/{invoice_id}/pdf")
def download_pdf(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("invoices", "view"))],
):
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    biz = get_or_create_settings(db)
    pdf = generate_invoice_pdf(inv, biz)
    filename = f"Rechnung_{inv.invoice_number or inv.id}.pdf"
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/{invoice_id}/duplicate", response_model=InvoiceResponse, status_code=201)
def duplicate_invoice(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    orig = db.query(Invoice).options(joinedload(Invoice.line_items), joinedload(Invoice.client)).filter(Invoice.id == invoice_id).first()
    if not orig:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    inv = Invoice(
        client_id=orig.client_id,
        invoice_date=date.today(),
        due_date=date.today() + timedelta(days=orig.payment_terms),
        billing_address=orig.billing_address,
        payment_terms=orig.payment_terms,
        bank_details=orig.bank_details,
        notes=orig.notes,
        language=orig.language,
        status=InvoiceStatus.DRAFT,
        created_by_id=current_user.id,
    )
    for li in orig.line_items:
        inv.line_items.append(InvoiceLineItem(
            service_id=li.service_id, description=li.description,
            quantity=li.quantity, unit_price=li.unit_price, vat_rate=li.vat_rate, position=li.position,
        ))
    recalc_invoice_totals(inv)
    db.add(inv)
    db.commit()
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).get(inv.id)
    return _to_response(inv)


@router.post("/{invoice_id}/cancel", response_model=InvoiceResponse)
def cancel_invoice(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    inv.status = InvoiceStatus.CANCELLED
    db.commit()
    log_action(db, current_user.id, "invoice_cancelled", "invoice", inv.id)
    return _to_response(inv)


@router.post("/{invoice_id}/credit-note", response_model=InvoiceResponse, status_code=201)
def create_credit_note(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("invoices"))],
):
    orig = db.query(Invoice).options(joinedload(Invoice.line_items), joinedload(Invoice.client)).filter(Invoice.id == invoice_id).first()
    if not orig:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    inv = Invoice(
        client_id=orig.client_id,
        invoice_number=generate_invoice_number(db, orig.client),
        invoice_date=date.today(),
        due_date=date.today(),
        billing_address=orig.billing_address,
        payment_terms=0,
        bank_details=orig.bank_details,
        notes=f"Storno/Gutschrift zu {orig.invoice_number}",
        language=orig.language,
        status=InvoiceStatus.REFUNDED,
        is_credit_note=True,
        credit_note_for_id=orig.id,
        created_by_id=current_user.id,
    )
    for li in orig.line_items:
        inv.line_items.append(InvoiceLineItem(
            description=f"Gutschrift: {li.description}",
            quantity=li.quantity, unit_price=-abs(li.unit_price), vat_rate=li.vat_rate, position=li.position,
        ))
    recalc_invoice_totals(inv)
    db.add(inv)
    db.commit()
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).get(inv.id)
    log_action(db, current_user.id, "credit_note_created", "invoice", inv.id)
    return _to_response(inv)


@router.post("/{invoice_id}/reminder", response_model=MessageResponse)
async def send_reminder(
    invoice_id: int,
    data: ReminderRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_permission("reminders"))],
):
    inv = db.query(Invoice).options(joinedload(Invoice.client), joinedload(Invoice.line_items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    if inv.reminder_paused:
        raise HTTPException(status_code=400, detail="Mahnungen pausiert")
    level_map = {"first": EmailType.REMINDER_FIRST, "second": EmailType.REMINDER_SECOND, "final": EmailType.REMINDER_FINAL}
    email_type = level_map.get(data.level)
    if not email_type:
        raise HTTPException(status_code=400, detail="Ungültige Mahnstufe")
    await send_invoice_email(db, inv, email_type, data.cc, data.bcc, current_user.id)
    log_action(db, current_user.id, "reminder_sent", "invoice", inv.id, new_value={"level": data.level})
    return MessageResponse(message="Mahnung gesendet")


@router.post("/{invoice_id}/pause-reminders", response_model=MessageResponse)
def pause_reminders(
    invoice_id: int,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[User, Depends(require_permission("reminders"))],
):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Rechnung nicht gefunden")
    inv.reminder_paused = True
    inv.reminder_status = ReminderStatus.PAUSED
    db.commit()
    return MessageResponse(message="Mahnungen pausiert")
