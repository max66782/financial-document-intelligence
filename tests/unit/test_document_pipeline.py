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