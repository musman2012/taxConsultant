from __future__ import annotations

from datetime import datetime, date
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.common import BaseSchema


class WorkItemCreate(BaseModel):
    client_id: int
    service_id: int | None = None
    work_date: date | None = None
    staff_member_id: int | None = None
    description: str
    time_spent_hours: Decimal | None = None
    hourly_rate: Decimal | None = None
    fixed_fee: Decimal | None = None
    is_billable: bool = True


class WorkItemUpdate(BaseModel):
    client_id: int | None = None
    service_id: int | None = None
    work_date: date | None = None
    staff_member_id: int | None = None
    description: str | None = None
    time_spent_hours: Decimal | None = None
    hourly_rate: Decimal | None = None
    fixed_fee: Decimal | None = None
    is_billable: bool | None = None


class WorkItemResponse(BaseSchema):
    id: int
    client_id: int
    client_name: str | None = None
    service_id: int | None
    service_name: str | None = None
    work_date: date
    staff_member_id: int | None
    staff_name: str | None = None
    description: str
    time_spent_hours: Decimal | None
    hourly_rate: Decimal | None
    fixed_fee: Decimal | None
    is_billable: bool
    is_invoiced: bool
    invoice_id: int | None
    amount: Decimal | None = None
    created_at: datetime


class ConvertWorkItemsRequest(BaseModel):
    work_item_ids: list[int]
    client_id: int
