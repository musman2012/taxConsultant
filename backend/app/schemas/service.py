from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.models.service import UnitType
from app.schemas.common import BaseSchema


class ServiceCreate(BaseModel):
    name: str
    description: str | None = None
    default_price: Decimal = Decimal("0")
    vat_rate: Decimal = Decimal("19")
    unit_type: UnitType = UnitType.FIXED
    is_active: bool = True


class ServiceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    default_price: Decimal | None = None
    vat_rate: Decimal | None = None
    unit_type: UnitType | None = None
    is_active: bool | None = None


class ServiceResponse(BaseSchema):
    id: int
    name: str
    description: str | None
    default_price: Decimal
    vat_rate: Decimal
    unit_type: UnitType
    is_active: bool
    created_at: datetime
