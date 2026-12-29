
from decimal import Decimal
from pathlib import Path

from src.extraction.pdf_extractor import (
    extract_bank_transactions_from_pdf,
)


PDF_PATH = Path("tests/fixtures/sample_bank_statement.pdf")


def test_extract_bank_statement_transactions():
    transactions = extract_bank_transactions_from_pdf(str(PDF_PATH))

    assert len(transactions) == 2

    total_debits = sum(
        (item["debit"] or Decimal("0") for item in transactions),
        Decimal("0"),
    )

    total_credits = sum(
        (item["credit"] or Decimal("0") for item in transactions),
        Decimal("0"),
    )

    assert total_debits == Decimal("3000.00")
    assert total_credits == Decimal("15000.00")

    assert transactions[0]["description"] == "Salary Credit"
    assert transactions[0]["credit"] == Decimal("15000.00")
    assert transactions[0]["balance"] == Decimal("65000.00")

    assert transactions[1]["description"] == "Rent Payment"
    assert transactions[1]["debit"] == Decimal("3000.00")
    assert transactions[1]["balance"] == Decimal("62000.00")
