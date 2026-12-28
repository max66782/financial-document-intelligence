
from pathlib import Path

from app.schemas.documents import (
    BankStatementSchema,
    BankTransaction,
)

from src.extraction.pdf_extractor import (
    extract_text_from_pdf,
    extract_bank_transactions_from_pdf,
)
from src.extraction.document_router import detect_document_type
from src.llm.extraction_service import extract_document
from src.validation.validation_service import validate_business_rules

from src.database.session import SessionLocal
from src.database.document_repository import save_document


def extract_and_validate_document(file_path: str) -> dict:
    """
    Extract and validate a financial PDF without database persistence.
    """

    path = Path(file_path)

    if path.suffix.lower() != ".pdf":
        raise ValueError("Only PDF files are supported.")

    # Step 1: Extract PDF text
    document_text = extract_text_from_pdf(str(path))

    # Step 2: Detect document type
    document_type = detect_document_type(document_text)

    # Step 3: Extract structured information using the LLM
    document = extract_document(
        document_text,
        document_type,
    )

    extraction_errors = []

    # Step 4: Replace LLM transactions with deterministic extraction
    if isinstance(document, BankStatementSchema):
        try:
            transactions = extract_bank_transactions_from_pdf(
                str(path)
            )

            validated_transactions = [
                BankTransaction.model_validate(transaction)
                for transaction in transactions
            ]

            document = document.model_copy(
                update={"transactions": validated_transactions}
            )

        except ValueError as exc:
            extraction_errors.append(
                f"Deterministic transaction extraction failed. "
                f"LLM transactions require manual verification: {exc}"
            )

    # Step 5: Apply deterministic business rules
    validation_errors = (
        extraction_errors
        + validate_business_rules(document)
    )

    # Step 6: Determine processing status
    status = (
        "passed"
        if not validation_errors
        else "review_required"
    )

    return {
        "file_name": path.name,
        "document_type": document_type,
        "status": status,
        "document": document,
        "validation_errors": validation_errors,
    }


def process_document(
    file_path: str,
    session_factory=SessionLocal,
) -> dict:
    """
    Process a financial PDF and persist the result in PostgreSQL.
    """

    result = extract_and_validate_document(file_path)

    extracted_data = result["document"].model_dump(mode="json")

    db = session_factory()

    try:
        saved_document = save_document(
            db=db,
            file_name=result["file_name"],
            document_type=result["document_type"],
            status=result["status"],
            extracted_data=extracted_data,
            validation_errors=result["validation_errors"],
        )

        document_id = saved_document.id

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    return {
        "document_id": document_id,
        **result,
    }
