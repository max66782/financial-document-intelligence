
from decimal import Decimal
from pathlib import Path

import pytest

from src.extraction.pdf_extractor import (
    extract_invoice_line_items_from_pdf,
)


PDF_PATH = Path(
    "tests/fixtures/sample_invoice_with_line_items.pdf"
)


def test_extract_invoice_line_items():
    line_items = extract_invoice_line_items_from_pdf(
        str(PDF_PATH)
    )

    assert len(line_items) == 2

    assert line_items[0] == {
        "description": "Laptop Stand",
        "quantity": Decimal("2"),
        "unit_price": Decimal("750.00"),
        "amount": Decimal("1500.00"),
    }

    assert line_items[1] == {
        "description": "Wireless Keyboard",
        "quantity": Decimal("1"),
        "unit_price": Decimal("1200.00"),
        "amount": Decimal("1200.00"),
    }


def test_extract_invoice_line_items_missing_file():
    with pytest.raises(FileNotFoundError):
        extract_invoice_line_items_from_pdf(
            "tests/fixtures/nonexistent_invoice.pdf"
        )


def test_extract_invoice_line_items_without_table():
    with pytest.raises(ValueError, match="No supported invoice line-item table found"):
        extract_invoice_line_items_from_pdf(
            "tests/fixtures/sample_invoice.pdf"
        )
