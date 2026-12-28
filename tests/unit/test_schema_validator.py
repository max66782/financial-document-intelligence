
import pytest
from pydantic import ValidationError

from src.validation.schema_validator import validate_document


def test_valid_invoice():
    invoice = validate_document(
        "invoice",
        {
            "invoice_number": "INV-001",
            "subtotal": "10000",
            "tax": "1800",
            "total": "11800",
        },
    )

    assert invoice.invoice_number == "INV-001"
    assert invoice.total == 11800


def test_valid_bank_statement():
    statement = validate_document(
        "bank_statement",
        {
            "bank_name": "HDFC Bank",
            "statement_start_date": "2026-12-01",
            "statement_end_date": "2026-12-31",
            "opening_balance": "50000",
            "closing_balance": "62000",
        },
    )

    assert statement.bank_name == "HDFC Bank"
    assert statement.closing_balance == 62000


def test_missing_required_invoice_field():
    with pytest.raises(ValidationError):
        validate_document(
            "invoice",
            {"total": "11800"},
        )


def test_unsupported_document_type():
    with pytest.raises(ValueError, match="Unsupported document type"):
        validate_document("receipt", {})
