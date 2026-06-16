from __future__ import annotations

import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from app.models.invoice import Invoice
from app.models.settings import BusinessSettings


def _para(text: str | None) -> str:
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def format_euro(amount) -> str:
    return f"{Decimal(str(amount)):,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def generate_invoice_pdf(invoice: Invoice, settings: BusinessSettings) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=2 * cm, leftMargin=2 * cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontSize=18, spaceAfter=12)
    normal = styles["Normal"]

    elements = []
    is_de = invoice.language == "de"

    elements.append(Paragraph(_para(settings.consultancy_name or "Steuerberatung"), title_style))
    if settings.address:
        elements.append(Paragraph(_para(settings.address), normal))
    elements.append(Spacer(1, 0.5 * cm))

    inv_label = "RECHNUNG" if is_de else "INVOICE"
    if invoice.is_credit_note:
        inv_label = "GUTSCHRIFT" if is_de else "CREDIT NOTE"
    elements.append(Paragraph(
        f"<b>{inv_label} {_para(invoice.invoice_number or 'ENTWURF')}</b>", title_style
    ))

    client = invoice.client
    if not client:
        raise ValueError("Rechnung hat keinen zugeordneten Mandanten")
    client_info = f"<b>{_para(client.name)}</b>"
    address = invoice.billing_address or client.billing_address
    if address:
        client_info += f"<br/>{_para(address)}"
    if client.vat_id:
        label = "USt-IdNr." if is_de else "VAT ID"
        client_info += f"<br/>{label}: {_para(client.vat_id)}"

    elements.append(Paragraph(client_info, normal))
    elements.append(Spacer(1, 0.5 * cm))

    date_label = "Rechnungsdatum" if is_de else "Invoice date"
    due_label = "Fällig am" if is_de else "Due date"
    elements.append(Paragraph(
        f"{date_label}: {invoice.invoice_date.strftime('%d.%m.%Y')}<br/>"
        f"{due_label}: {invoice.due_date.strftime('%d.%m.%Y')}",
        normal,
    ))
    elements.append(Spacer(1, 0.5 * cm))

    desc_h = "Beschreibung" if is_de else "Description"
    qty_h = "Menge" if is_de else "Qty"
    price_h = "Einzelpreis" if is_de else "Unit price"
    vat_h = "MwSt." if is_de else "VAT"
    total_h = "Gesamt" if is_de else "Total"

    data = [[desc_h, qty_h, price_h, vat_h + " %", total_h]]
    for item in sorted(invoice.line_items, key=lambda x: x.position):
        data.append([
            _para(item.description).replace("<br/>", " "),
            str(item.quantity),
            format_euro(item.unit_price),
            f"{item.vat_rate}%",
            format_euro(item.gross_amount),
        ])

    table = Table(data, colWidths=[8 * cm, 2 * cm, 3 * cm, 2 * cm, 3 * cm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5f5f5")]),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 0.5 * cm))

    net_label = "Netto" if is_de else "Net"
    vat_label = "MwSt." if is_de else "VAT"
    gross_label = "Brutto" if is_de else "Gross"
    totals = [
        [f"{net_label}:", format_euro(invoice.net_amount)],
        [f"{vat_label}:", format_euro(invoice.vat_amount)],
        [f"<b>{gross_label}:</b>", f"<b>{format_euro(invoice.gross_amount)}</b>"],
    ]
    totals_table = Table(totals, colWidths=[14 * cm, 4 * cm], hAlign="RIGHT")
    totals_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
    ]))
    elements.append(totals_table)
    elements.append(Spacer(1, 0.5 * cm))

    if settings.iban:
        bank_label = "Bankverbindung" if is_de else "Bank details"
        bank_info = f"{bank_label}: IBAN {settings.iban}"
        if settings.bic:
            bank_info += f", BIC {settings.bic}"
        elements.append(Paragraph(bank_info, normal))

    if invoice.notes:
        elements.append(Spacer(1, 0.3 * cm))
        elements.append(Paragraph(_para(invoice.notes), normal))

    if settings.default_invoice_footer:
        elements.append(Spacer(1, 0.5 * cm))
        elements.append(Paragraph(f"<i>{_para(settings.default_invoice_footer)}</i>", normal))

    doc.build(elements)
    return buffer.getvalue()
