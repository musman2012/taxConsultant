from decimal import Decimal

from pydantic import BaseModel


class DashboardStats(BaseModel):
    invoiced_this_month: Decimal
    paid_this_month: Decimal
    overdue_amount: Decimal
    unpaid_invoices_count: int
    overdue_invoices_count: int
    unbilled_work_amount: Decimal
    unbilled_work_count: int
    upcoming_recurring_count: int


class TopClient(BaseModel):
    client_id: int
    client_name: str
    revenue: Decimal


class LatePayer(BaseModel):
    client_id: int
    client_name: str
    overdue_count: int


class DashboardResponse(BaseModel):
    stats: DashboardStats
    top_clients: list[TopClient]
    late_payers: list[LatePayer]
    upcoming_recurring: list[dict]
