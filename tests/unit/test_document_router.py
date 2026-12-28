
import pytest

from src.extraction.document_router import detect_document_type


def test_detect_invoice():
    text = """
    TAX INVOICE
    Invoice Number: INV-001
    Vendor: ABC Technologies
    """

    assert detect_document_type(text) == "invoice"


def test_detect_bank_statement():
    text = """
    BANK STATEMENT
    Opening Balance: 50000
    Closing Balance: 62000
    Transaction Date: 2026-12-05
    """

    assert detect_document_type(text) == "bank_statement"


def test_reject_ambiguous_document():
    text = "General financial information."

    with pytest.raises(
        ValueError,
        match="Unable to confidently identify document type",
    ):
        detect_document_type(text)
