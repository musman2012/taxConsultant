from __future__ import annotations

import logging
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib
from sqlalchemy.orm import Session

from app.config import settings as app_settings
from app.models.email_log import EmailLog, EmailStatus, EmailType
from app.models.invoice import Invoice, ReminderStatus
from app.models.settings import BusinessSettings
from app.services.email_config import format_from_header
from app.services.invoice_number import get_or_create_settings
from app.services.pdf_generator import generate_invoice_pdf

logger = logging.getLogger(__name__)

TEMPLATES_DE = {
    EmailType.INVOICE: {
        "subject": "Rechnung {invoice_number} von {company}",
        "body": """Sehr geehrte Damen und Herren,

anbei erhalten Sie die Rechnung {invoice_number} über {amount}.

Zahlungsziel: {due_date}

Mit freundlichen Grüßen
{company}""",
    },
    EmailType.REMINDER_FIRST: {
        "subject": "Zahlungserinnerung – Rechnung {invoice_number}",
        "body": """Sehr geehrte Damen und Herren,

wir möchten Sie freundlich an die offene Rechnung {invoice_number} über {amount} erinnern.
Fälligkeitsdatum war der {due_date}.

Bitte überweisen Sie den Betrag zeitnah.

Mit freundlichen Grüßen
{company}""",
    },
    EmailType.REMINDER_SECOND: {
        "subject": "2. Mahnung – Rechnung {invoice_number}",
        "body": """Sehr geehrte Damen und Herren,

trotz unserer Zahlungserinnerung ist die Rechnung {invoice_number} über {amount} noch offen.
Bitte begleichen Sie den Betrag umgehend.

Mit freundlichen Grüßen
{company}""",
    },
    EmailType.REMINDER_FINAL: {
        "subject": "Letzte Mahnung – Rechnung {invoice_number}",
        "body": """Sehr geehrte Damen und Herren,

dies ist unsere letzte Mahnung bezüglich Rechnung {invoice_number} über {amount}.
Bitte zahlen Sie innerhalb von 7 Tagen, andernfalls behalten wir uns weitere Schritte vor.

Mit freundlichen Grüßen
{company}""",
    },
}

TEMPLATES_EN = {
    EmailType.INVOICE: {
        "subject": "Invoice {invoice_number} from {company}",
        "body": """Dear Sir or Madam,

Please find attached invoice {invoice_number} for {amount}.

Due date: {due_date}

Best regards
{company}""",
    },
    EmailType.REMINDER_FIRST: {
        "subject": "Payment reminder – Invoice {invoice_number}",
        "body": """Dear Sir or Madam,

This is a friendly reminder that invoice {invoice_number} for {amount} is outstanding.
Due date was {due_date}.

Best regards
{company}""",
    },
    EmailType.REMINDER_SECOND: {
        "subject": "Second reminder – Invoice {invoice_number}",
        "body": """Dear Sir or Madam,

Despite our previous reminder, invoice {invoice_number} for {amount} remains unpaid.
Please settle the amount promptly.

Best regards
{company}""",
    },
    EmailType.REMINDER_FINAL: {
        "subject": "Final reminder – Invoice {invoice_number}",
        "body": """Dear Sir or Madam,

This is our final reminder regarding invoice {invoice_number} for {amount}.
Please pay within 7 days.

Best regards
{company}""",
    },
}


def _format_amount(amount) -> str:
    return f"{float(amount):,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def render_template(invoice: Invoice, email_type: EmailType, biz: BusinessSettings) -> tuple[str, str]:
    templates = TEMPLATES_DE if invoice.language == "de" else TEMPLATES_EN
    tpl = templates[email_type]
    ctx = {
        "invoice_number": invoice.invoice_number or "ENTWURF",
        "amount": _format_amount(invoice.gross_amount),
        "due_date": invoice.due_date.strftime("%d.%m.%Y"),
        "company": biz.consultancy_name or "Steuerberatung",
    }
    return tpl["subject"].format(**ctx), tpl["body"].format(**ctx)


async def send_invoice_email(
    db: Session,
    invoice: Invoice,
    email_type: EmailType = EmailType.INVOICE,
    cc: str | None = None,
    bcc: str | None = None,
    user_id: int | None = None,
) -> EmailLog:
    biz = get_or_create_settings(db)
    recipient = invoice.client.email
    if not recipient:
        log = EmailLog(
            invoice_id=invoice.id,
            email_type=email_type,
            recipient="",
            subject="",
            status=EmailStatus.FAILED,
            error_message="Keine E-Mail-Adresse beim Mandanten",
            sent_by_id=user_id,
        )
        db.add(log)
        db.commit()
        return log

    subject, body = render_template(invoice, email_type, biz)
    log = EmailLog(
        invoice_id=invoice.id,
        email_type=email_type,
        recipient=recipient,
        cc=cc,
        bcc=bcc,
        subject=subject,
        body=body,
        sent_by_id=user_id,
    )
    db.add(log)
    db.flush()

    try:
        pdf_bytes = None
        if email_type == EmailType.INVOICE:
            pdf_bytes = generate_invoice_pdf(invoice, biz)

        if app_settings.smtp_host:
            from_address = format_from_header(biz)
            if not from_address:
                raise ValueError(
                    "Keine Absender-Adresse. SMTP_USER in .env setzen oder unter Einstellungen konfigurieren."
                )
            msg = MIMEMultipart()
            msg["From"] = from_address
            msg["To"] = recipient
            if cc:
                msg["Cc"] = cc
            msg["Subject"] = subject
            msg.attach(MIMEText(body, "plain", "utf-8"))

            if pdf_bytes is not None:
                attachment = MIMEApplication(pdf_bytes, _subtype="pdf")
                attachment.add_header(
                    "Content-Disposition", "attachment",
                    filename=f"Rechnung_{invoice.invoice_number}.pdf",
                )
                msg.attach(attachment)

            await aiosmtplib.send(
                msg,
                hostname=app_settings.smtp_host,
                port=app_settings.smtp_port,
                username=app_settings.smtp_user or None,
                password=app_settings.smtp_password or None,
                start_tls=app_settings.smtp_port != 465,
                use_tls=app_settings.smtp_port == 465,
            )
            log.status = EmailStatus.SENT
        else:
            log.status = EmailStatus.SENT
            log.error_message = "SMTP_NOT_CONFIGURED"
            logger.info("SMTP not configured – email logged only: %s to %s", subject, recipient)

        if email_type == EmailType.REMINDER_FIRST:
            invoice.reminder_status = ReminderStatus.FIRST_SENT
        elif email_type == EmailType.REMINDER_SECOND:
            invoice.reminder_status = ReminderStatus.SECOND_SENT
        elif email_type == EmailType.REMINDER_FINAL:
            invoice.reminder_status = ReminderStatus.FINAL_SENT

    except Exception as e:
        log.status = EmailStatus.FAILED
        log.error_message = str(e)
        logger.exception("Email send failed")

    db.commit()
    db.refresh(log)
    return log
