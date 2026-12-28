
from decimal import Decimal
from pathlib import Path

from src.extraction.pdf_extractor import (
    extract_bank_transactions_from_pdf,
)


PDF_PATH = Path(
    "data/evaluation/real_world/bank_statements/sample-bank-statement.pdf"
)


def test_extract_bank_statement_transactions():
    transactions = extract_bank_transactions_from_pdf(str(PDF_PATH))

    assert len(transactions) == 32
    

    total_debits = sum(
        (item["debit"] or Decimal("0") for item in transactions),
        Decimal("0"),
    )

    total_credits = sum(
        (item["credit"] or Decimal("0") for item in transactions),
        Decimal("0"),
    )

    assert total_debits == Decimal("69405.65")
    assert total_credits == Decimal("67911.48")

    assert transactions[0]["description"] == "Salary - Example Traders (fictional)"
    assert transactions[0]["credit"] == Decimal("62500.00")

    assert transactions[-1]["description"] == "SMS alerts charge"
    assert transactions[-1]["debit"] == Decimal("15.00")
    assert transactions[-1]["balance"] == Decimal("46736.38")
