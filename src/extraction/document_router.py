
import re


def detect_document_type(text: str) -> str:
    """
    Identify whether extracted PDF text represents
    an invoice or bank statement.

    Returns:
        "invoice" or "bank_statement"

    Raises:
        ValueError: If document type cannot be identified.
    """

    normalized_text = text.lower()

    invoice_patterns = [
        r"\binvoice\b",
        r"\btax invoice\b",
        r"\binvoice number\b",
        r"\bbill to\b",
    ]

    bank_statement_patterns = [
        r"\bbank statement\b",
        r"\baccount statement\b",
        r"\bopening balance\b",
        r"\bclosing balance\b",
        r"\btransaction date\b",
    ]

    invoice_score = sum(
        bool(re.search(pattern, normalized_text))
        for pattern in invoice_patterns
    )

    bank_statement_score = sum(
        bool(re.search(pattern, normalized_text))
        for pattern in bank_statement_patterns
    )

    if invoice_score > bank_statement_score and invoice_score > 0:
        return "invoice"

    if (
        bank_statement_score > invoice_score
        and bank_statement_score > 0
    ):
        return "bank_statement"

    raise ValueError(
        "Unable to confidently identify document type."
    )
