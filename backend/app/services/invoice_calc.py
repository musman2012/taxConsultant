from decimal import Decimal, ROUND_HALF_UP

from app.models.invoice import Invoice, InvoiceLineItem


def calc_line_item(item: InvoiceLineItem) -> InvoiceLineItem:
    qty = Decimal(str(item.quantity))
    price = Decimal(str(item.unit_price))
    vat_rate = Decimal(str(item.vat_rate))

    net = (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    vat = (net * vat_rate / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    gross = net + vat

    item.net_amount = net
    item.vat_amount = vat
    item.gross_amount = gross
    return item


def recalc_invoice_totals(invoice: Invoice) -> Invoice:
    net = Decimal("0")
    vat = Decimal("0")
    gross = Decimal("0")
    for item in invoice.line_items:
        calc_line_item(item)
        net += Decimal(str(item.net_amount))
        vat += Decimal(str(item.vat_amount))
        gross += Decimal(str(item.gross_amount))
    invoice.net_amount = net
    invoice.vat_amount = vat
    invoice.gross_amount = gross
    return invoice
