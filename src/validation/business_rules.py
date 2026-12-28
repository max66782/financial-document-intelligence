
from decimal import Decimal

from app.schemas.documents import InvoiceSchema


def validate_invoice_totals(
    invoice: InvoiceSchema,
    tolerance: Decimal = Decimal("0.01"),
) -> list[str]:
    """
    Check whether subtotal + tax matches invoice total.

    Returns a list of validation errors.
    An empty list means the check passed.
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

    return errors


from app.schemas.documents import BankStatementSchema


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
