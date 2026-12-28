from app.schemas.documents import (
    InvoiceSchema,
    BankStatementSchema,
)

from src.validation.business_rules import (
    validate_invoice_totals,
    validate_bank_statement_balance,
)


def validate_business_rules(document) -> list[str]:
    """
    Apply deterministic business rules based on document type.

    Returns:
        Empty list if validation passes.
        List of errors if validation fails.

    Raises:
        TypeError: If an unsupported document model is provided.
    """

    if isinstance(document, InvoiceSchema):
        return validate_invoice_totals(document)

    if isinstance(document, BankStatementSchema):
        return validate_bank_statement_balance(document)

    raise TypeError(
        f"Unsupported document model: {type(document).__name__}"
    )
