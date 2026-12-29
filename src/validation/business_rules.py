
from decimal import Decimal

from app.schemas.documents import InvoiceSchema, BankStatementSchema


def validate_invoice_totals(
    invoice: InvoiceSchema,
    tolerance: Decimal = Decimal("0.01"),
) -> list[str]:
    """
    Validate invoice totals and line-item arithmetic.

    Checks:
    1. Subtotal + tax = invoice total.
    2. Quantity * unit price = line-item amount.
    3. Sum of line-item amounts = invoice subtotal.
    """

    errors = []

    if invoice.subtotal is None or invoice.tax is None:
        errors.append(
            "Cannot reconcile invoice: subtotal or tax is missing."
        )
        return errors

    expected_total = invoice.subtotal + invoice.tax
    difference = abs(expected_total - invoice.total)

    if difference > tolerance:
        errors.append(
            f"Invoice total mismatch: expected {expected_total}, "
            f"but received {invoice.total}."
        )

    # Metadata-only invoices have no line items to reconcile.
    if not invoice.line_items:
        return errors

    line_items_total = Decimal("0")

    for index, item in enumerate(invoice.line_items, start=1):
        if (
            item.quantity is None
            or item.unit_price is None
            or item.amount is None
        ):
            errors.append(
                f"Line item {index} has missing financial values."
            )
            continue

        expected_amount = item.quantity * item.unit_price
        item_difference = abs(expected_amount - item.amount)

        if item_difference > tolerance:
            errors.append(
                f"Line item amount mismatch at row {index}: "
                f"expected {expected_amount}, "
                f"but received {item.amount}."
            )

        line_items_total += item.amount

    subtotal_difference = abs(line_items_total - invoice.subtotal)

    if subtotal_difference > tolerance:
        errors.append(
            f"Line items subtotal mismatch: expected "
            f"{invoice.subtotal}, but line items sum to "
            f"{line_items_total}."
        )

    return errors


def validate_bank_statement_balance(
    statement: BankStatementSchema,
    tolerance: Decimal = Decimal("0.01"),
) -> list[str]:
    """
    Check whether opening balance + credits - debits
    matches the closing balance.
    """

    errors = []

    total_credits = sum(
        (transaction.credit or Decimal("0"))
        for transaction in statement.transactions
    )

    total_debits = sum(
        (transaction.debit or Decimal("0"))
        for transaction in statement.transactions
    )

    expected_closing = (
        statement.opening_balance
        + total_credits
        - total_debits
    )

    difference = abs(expected_closing - statement.closing_balance)

    if difference > tolerance:
        errors.append(
            f"Bank statement balance mismatch: expected "
            f"{expected_closing}, but received "
            f"{statement.closing_balance}."
        )

    return errors
