
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.session import Base
from src.database.models import Document, ReviewQueue
from src.database.document_repository import (
    save_document,
    get_document,
    get_pending_reviews,
)

from src.database.document_repository import (
    save_document,
    get_document,
    get_pending_reviews,
    resolve_review,
)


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


@pytest.fixture
def db():
    Base.metadata.create_all(bind=test_engine)

    session = TestSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


def test_save_valid_document(db):
    document = save_document(
        db=db,
        file_name="test_invoice.pdf",
        document_type="invoice",
        status="passed",
        extracted_data={"invoice_number": "INV-001"},
        validation_errors=[],
    )

    assert document.id is not None
    assert document.status == "passed"
    assert document.review_item is None


def test_save_document_creates_review_item(db):
    document = save_document(
        db=db,
        file_name="invalid_invoice.pdf",
        document_type="invoice",
        status="review_required",
        extracted_data={"invoice_number": "INV-002"},
        validation_errors=["Invoice total mismatch"],
    )

    assert document.review_item is not None
    assert document.review_item.status == "pending"
    assert document.review_item.review_reason == [
        "Invoice total mismatch"
    ]


def test_get_document(db):
    saved = save_document(
        db=db,
        file_name="lookup_invoice.pdf",
        document_type="invoice",
        status="passed",
        extracted_data={"invoice_number": "INV-003"},
        validation_errors=[],
    )

    retrieved = get_document(db, saved.id)

    assert retrieved is not None
    assert retrieved.file_name == "lookup_invoice.pdf"


def test_get_pending_reviews(db):
    save_document(
        db=db,
        file_name="review_invoice.pdf",
        document_type="invoice",
        status="review_required",
        extracted_data={"invoice_number": "INV-004"},
        validation_errors=["Missing tax information"],
    )

    pending = get_pending_reviews(db)

    assert len(pending) == 1
    assert pending[0].status == "pending"
    assert pending[0].review_reason == [
        "Missing tax information"
    ]


def test_approve_pending_review(db):
    document = save_document(
        db=db,
        file_name="approval_test.pdf",
        document_type="invoice",
        status="review_required",
        extracted_data={"invoice_number": "INV-005"},
        validation_errors=["Invoice total mismatch"],
    )

    review = resolve_review(
        db=db,
        review_id=document.review_item.id,
        decision="approved",
        reviewer_notes="Verified against the original invoice.",
    )

    assert review.status == "approved"
    assert review.reviewer_notes == (
        "Verified against the original invoice."
    )
    assert review.reviewed_at is not None


def test_reject_pending_review(db):
    document = save_document(
        db=db,
        file_name="rejection_test.pdf",
        document_type="invoice",
        status="review_required",
        extracted_data={"invoice_number": "INV-006"},
        validation_errors=["Missing tax information"],
    )

    review = resolve_review(
        db=db,
        review_id=document.review_item.id,
        decision="rejected",
        reviewer_notes="Tax information could not be verified.",
    )

    assert review.status == "rejected"
    assert review.reviewed_at is not None


def test_reject_invalid_review_decision(db):
    with pytest.raises(ValueError, match="Decision must be"):
        resolve_review(
            db=db,
            review_id=999,
            decision="invalid",
        )



def test_cannot_resolve_review_twice(db):
    document = save_document(
        db=db,
        file_name="duplicate_review_test.pdf",
        document_type="invoice",
        status="review_required",
        extracted_data={"invoice_number": "INV-007"},
        validation_errors=["Invoice total mismatch"],
    )

    review_id = document.review_item.id

    resolve_review(
        db=db,
        review_id=review_id,
        decision="approved",
    )

    with pytest.raises(
        ValueError,
        match="already been resolved",
    ):
        resolve_review(
            db=db,
            review_id=review_id,
            decision="rejected",
        )
