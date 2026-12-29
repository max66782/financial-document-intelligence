from decimal import Decimal
from datetime import date

from app.schemas.documents import InvoiceSchema
import src.services.document_pipeline as pipeline
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.session import Base
from src.database.models import Document, ReviewQueue
from src.services.document_pipeline import process_document


TEST_DATABASE_URL = (
    "postgresql+psycopg://krishnbhushansingh"
    "@localhost:5432/financial_docs_test_db"
)

test_engine = create_engine(TEST_DATABASE_URL)

TestSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)


def setup_test_database():
    Base.metadata.create_all(bind=test_engine)


def teardown_test_database():
    Base.metadata.drop_all(bind=test_engine)


def test_process_invoice_pipeline():
    setup_test_database()

    try:
        result = process_document(
            "tests/fixtures/sample_invoice.pdf",
            session_factory=TestSessionLocal,
        )

        assert result["document_type"] == "invoice"
        assert result["status"] == "passed"
        assert result["validation_errors"] == []

        assert result["document"].invoice_number == "INV-2026-001"
        assert result["document"].total == 11800
        assert result["document_id"] is not None

    finally:
        teardown_test_database()


def test_process_bank_statement_pipeline():
    setup_test_database()

    try:
        result = process_document(
            "tests/fixtures/sample_bank_statement.pdf",
            session_factory=TestSessionLocal,
        )

        assert result["document_type"] == "bank_statement"
        assert result["status"] == "passed"
        assert result["validation_errors"] == []

        assert result["document"].bank_name == "HDFC BANK"
        assert result["document"].closing_balance == 62000
        assert len(result["document"].transactions) == 2
        assert result["document_id"] is not None

    finally:
        teardown_test_database()


def test_unsupported_invoice_table_requires_review(monkeypatch):
    invoice = InvoiceSchema(
        invoice_number="INV-2026-099",
        invoice_date=date(2026, 12, 28),
        subtotal=Decimal("6200.00"),
        tax=Decimal("1116.00"),
        total=Decimal("7316.00"),
    )

    monkeypatch.setattr(
        pipeline,
        "extract_text_from_pdf",
        lambda path: "TAX INVOICE",
    )
    monkeypatch.setattr(
        pipeline,
        "detect_document_type",
        lambda text: "invoice",
    )
    monkeypatch.setattr(
        pipeline,
        "extract_document",
        lambda text, document_type: invoice,
    )
    monkeypatch.setattr(
        pipeline,
        "has_invoice_line_item_table",
        lambda path: False,
    )
    monkeypatch.setattr(
        pipeline,
        "has_invoice_table_indicators",
        lambda path: True,
    )

    result = pipeline.extract_and_validate_document(
        "tests/fixtures/sample_invoice_unsupported_layout.pdf"
    )

    assert result["document_type"] == "invoice"
    assert result["status"] == "review_required"
    assert result["document"].line_items == []
    assert any(
        "unsupported layout" in error.lower()
        for error in result["validation_errors"]
    )
