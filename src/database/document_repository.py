
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Document, ReviewQueue
from datetime import datetime, timezone


def save_document(
    db: Session,
    file_name: str,
    document_type: str,
    status: str,
    extracted_data: dict,
    validation_errors: list[str],
) -> Document:
    document = Document(
        file_name=file_name,
        document_type=document_type,
        status=status,
        extracted_data=extracted_data,
        validation_errors=validation_errors,
    )

    if status == "review_required":
        document.review_item = ReviewQueue(
            status="pending",
            review_reason=validation_errors,
        )

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


def get_document(
    db: Session,
    document_id: int,
) -> Document | None:
    return db.get(Document, document_id)


def get_pending_reviews(
    db: Session,
) -> list[ReviewQueue]:
    statement = (
        select(ReviewQueue)
        .where(ReviewQueue.status == "pending")
        .order_by(ReviewQueue.created_at.asc())
    )

    return list(db.scalars(statement).all())



def resolve_review(
    db: Session,
    review_id: int,
    decision: str,
    reviewer_notes: str | None = None,
) -> ReviewQueue:
    """
    Approve or reject a pending review item.

    Allowed decisions:
        approved
        rejected
    """

    if decision not in ("approved", "rejected"):
        raise ValueError(
            "Decision must be 'approved' or 'rejected'."
        )

    review = db.get(ReviewQueue, review_id)

    if review is None:
        raise ValueError(
            f"Review item {review_id} not found."
        )

    if review.status != "pending":
        raise ValueError(
            "This review item has already been resolved."
        )

    review.status = decision
    review.reviewer_notes = reviewer_notes
    review.reviewed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(review)

    return review


def get_documents(
    db: Session,
    limit: int = 50,
    offset: int = 0,
) -> list[Document]:
    statement = (
        select(Document)
        .order_by(Document.created_at.desc())
        .offset(offset)
        .limit(limit)
    )

    return list(db.scalars(statement).all())
