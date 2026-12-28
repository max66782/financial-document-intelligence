
from pydantic import ValidationError

from app.schemas.documents import (
    InvoiceSchema,
    BankStatementSchema,
)


SCHEMA_MAP = {
    "invoice": InvoiceSchema,
    "bank_statement": BankStatementSchema,
}


def validate_document(document_type: str, data: dict):
    """
    Validate extracted document data against its Pydantic schema.

    Returns:
        Validated Pydantic model.

    Raises:
        ValueError: If document type is unsupported.
        ValidationError: If document data is invalid.
    """

    schema = SCHEMA_MAP.get(document_type)

    if schema is None:
        raise ValueError(
            f"Unsupported document type: {document_type}"
        )

    return schema.model_validate(data)
