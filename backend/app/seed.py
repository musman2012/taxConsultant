from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.user import User, UserRole
from app.models.client import Client, ClientType, BillingFrequency, InvoiceLanguage
from app.models.service import Service, UnitType
from app.models.settings import BusinessSettings
from app.utils.auth import hash_password


def seed_database(db: Session):
    if db.query(User).first():
        return

    admin = User(
        email="admin@steuerberater.de",
        hashed_password=hash_password("admin123"),
        full_name="Administrator",
        role=UserRole.ADMIN,
    )
    staff = User(
        email="mitarbeiter@steuerberater.de",
        hashed_password=hash_password("staff123"),
        full_name="Max Mustermann",
        role=UserRole.STAFF,
    )
    db.add_all([admin, staff])

    settings = BusinessSettings(
        consultancy_name="Mustermann Steuerberatung GmbH",
        address="Musterstraße 1\n10115 Berlin",
        tax_number="27/123/45678",
        vat_id="DE123456789",
        iban="DE89370400440532013000",
        bic="COBADEFFXXX",
        default_vat_rate=Decimal("19"),
        default_payment_terms=14,
        invoice_number_format="{YEAR}-{NUMBER:04d}",
        email_sender_name="Mustermann Steuerberatung",
        email_sender_address=None,
        default_invoice_footer="Vielen Dank für Ihr Vertrauen.",
    )
    db.add(settings)

    clients = [
        Client(
            client_code="MUEL",
            name="Müller GmbH",
            contact_person="Hans Müller",
            email="hans@mueller-gmbh.de",
            phone="+49 30 123456",
            billing_address="Industriestr. 5\n10115 Berlin",
            vat_id="DE987654321",
            client_type=ClientType.GMBH,
            default_payment_terms=14,
            billing_frequency=BillingFrequency.MONTHLY,
        ),
        Client(
            client_code="SCHM",
            name="Schmidt Freelancer",
            contact_person="Anna Schmidt",
            email="anna@schmidt-freelance.de",
            client_type=ClientType.FREELANCER,
            default_payment_terms=7,
            default_language=InvoiceLanguage.DE,
        ),
    ]
    db.add_all(clients)

    services = [
        Service(name="Monatliche Buchhaltung", description="Laufende Buchführung", default_price=Decimal("250"), unit_type=UnitType.MONTHLY),
        Service(name="USt-Voranmeldung", description="Umsatzsteuervoranmeldung", default_price=Decimal("80"), unit_type=UnitType.FIXED),
        Service(name="Lohnabrechnung", description="Monatliche Lohnabrechnung", default_price=Decimal("45"), unit_type=UnitType.MONTHLY),
        Service(name="Jahresabschluss", description="Jahresabschluss erstellen", default_price=Decimal("1500"), unit_type=UnitType.YEARLY),
        Service(name="Einkommensteuererklärung", description="Private Steuererklärung", default_price=Decimal("350"), unit_type=UnitType.FIXED),
        Service(name="Beratung", description="Steuerberatung", default_price=Decimal("150"), unit_type=UnitType.HOURLY),
    ]
    db.add_all(services)
    db.commit()
