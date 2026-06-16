from fastapi import APIRouter

from app.api import auth, users, clients, services, invoices, payments, recurring, work_items, dashboard, reports, settings as settings_api, audit

api_router = APIRouter(prefix="/api")

api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(clients.router, prefix="/clients", tags=["Clients"])
api_router.include_router(services.router, prefix="/services", tags=["Services"])
api_router.include_router(invoices.router, prefix="/invoices", tags=["Invoices"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])
api_router.include_router(recurring.router, prefix="/recurring", tags=["Recurring"])
api_router.include_router(work_items.router, prefix="/work-items", tags=["Work Items"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports"])
api_router.include_router(settings_api.router, prefix="/settings", tags=["Settings"])
api_router.include_router(audit.router, prefix="/audit", tags=["Audit"])
