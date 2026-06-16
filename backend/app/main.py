import os
from contextlib import asynccontextmanager

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.services.payment_status import mark_overdue_invoices
from app.services.recurring_service import process_recurring_invoices
from app.seed import seed_database
from app.services.email_config import sync_sender_from_smtp

scheduler = BackgroundScheduler()


def run_scheduled_tasks():
    db = SessionLocal()
    try:
        mark_overdue_invoices(db)
        process_recurring_invoices(db)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    os.makedirs(settings.upload_dir, exist_ok=True)
    db = SessionLocal()
    try:
        seed_database(db)
        sync_sender_from_smtp(db)
    finally:
        db.close()
    scheduler.add_job(run_scheduled_tasks, "cron", hour=6, minute=0)
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(
    title=settings.app_name,
    description="Rechnungs- und Zahlungsverfolgungssystem für Steuerberater",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/health")
def health():
    return {"status": "ok"}
