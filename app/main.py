
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile

from src.services.document_pipeline import process_document
from src.database.session import SessionLocal
from src.database.document_repository import get_document
from fastapi import FastAPI, File, HTTPException, UploadFile, Query
from src.database.document_repository import (
    get_document,
    get_documents,
)
from src.database.document_repository import get_pending_reviews

from app.schemas.review import ReviewResolutionRequest

from src.database.document_repository import resolve_review


app = FastAPI(
    title="Financial Document Intelligence API",
    description=(
        "Automated invoice and bank statement "
        "extraction, validation, and review."
    ),
    version="1.0.0",
)

RAW_DATA_DIR = Path("data/raw")
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "financial-document-intelligence",
    }


@app.post("/documents/upload")
def upload_document(file: UploadFile = File(...)):
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported.",
        )

    stored_path = RAW_DATA_DIR / f"{uuid4().hex}.pdf"
    file_size = 0
    first_chunk = True

    try:
        with stored_path.open("wb") as destination:
            while chunk := file.file.read(1024 * 1024):
                file_size += len(chunk)

                if file_size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 10 MB size limit.",
                    )

                if first_chunk:
                    if not chunk.startswith(b"%PDF-"):
                        raise HTTPException(
                            status_code=400,
                            detail="Uploaded file is not a valid PDF.",
                        )
                    first_chunk = False

                destination.write(chunk)

        if file_size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        return process_document(str(stored_path))

    except HTTPException:
        stored_path.unlink(missing_ok=True)
        raise

    except ValueError as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail="Document processing failed.",
        ) from exc

    finally:
        file.file.close()


@app.get("/documents/{document_id}")
def retrieve_document(document_id: int):
    db = SessionLocal()

    try:
        document = get_document(db, document_id)

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        return {
            "document_id": document.id,
            "file_name": document.file_name,
            "document_type": document.document_type,
            "status": document.status,
            "extracted_data": document.extracted_data,
            "validation_errors": document.validation_errors,
            "created_at": document.created_at.isoformat(),
        }

    finally:
        db.close()


@app.get("/documents")
def list_documents(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    db = SessionLocal()

    try:
        documents = get_documents(
            db=db,
            limit=limit,
            offset=offset,
        )

        return {
            "count": len(documents),
            "limit": limit,
            "offset": offset,
            "documents": [
                {
                    "document_id": document.id,
                    "file_name": document.file_name,
                    "document_type": document.document_type,
                    "status": document.status,
                    "created_at": document.created_at.isoformat(),
                }
                for document in documents
            ],
        }

    finally:
        db.close()


@app.get("/reviews/pending")
def list_pending_reviews():
    db = SessionLocal()

    try:
        reviews = get_pending_reviews(db)

        return {
            "count": len(reviews),
            "reviews": [
                {
                    "review_id": review.id,
                    "document_id": review.document_id,
                    "file_name": review.document.file_name,
                    "document_type": review.document.document_type,
                    "review_status": review.status,
                    "review_reason": review.review_reason,
                    "created_at": review.created_at.isoformat(),
                }
                for review in reviews
            ],
        }

    finally:
        db.close()


@app.post("/reviews/{review_id}/resolve")
def resolve_document_review(
    review_id: int,
    request: ReviewResolutionRequest,
):
    db = SessionLocal()

    try:
        review = resolve_review(
            db=db,
            review_id=review_id,
            decision=request.decision,
            reviewer_notes=request.reviewer_notes,
        )

        return {
            "review_id": review.id,
            "document_id": review.document_id,
            "review_status": review.status,
            "reviewer_notes": review.reviewer_notes,
            "reviewed_at": review.reviewed_at.isoformat(),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=404 if "not found" in str(exc).lower() else 409,
            detail=str(exc),
        ) from exc

    finally:
        db.close()
