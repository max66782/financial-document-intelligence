
import pytest
import pymupdf

from src.extraction.pdf_extractor import extract_text_from_pdf


def test_extract_text_from_valid_pdf():
    text = extract_text_from_pdf(
        "tests/fixtures/sample_invoice.pdf"
    )

    assert "TAX INVOICE" in text
    assert "INV-2026-001" in text
    assert "Total Amount: 11800.00" in text


def test_missing_pdf_file():
    with pytest.raises(FileNotFoundError):
        extract_text_from_pdf(
            "tests/fixtures/nonexistent.pdf"
        )


def test_pdf_without_extractable_text(tmp_path):
    pdf_path = tmp_path / "empty.pdf"

    document = pymupdf.open()
    document.new_page()
    document.save(pdf_path)
    document.close()

    with pytest.raises(
        ValueError,
        match="No extractable text found",
    ):
        extract_text_from_pdf(str(pdf_path))
