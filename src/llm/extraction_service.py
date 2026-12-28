
from src.llm.client import OllamaClient
from src.llm.prompts import (
    INVOICE_EXTRACTION_PROMPT,
    BANK_STATEMENT_EXTRACTION_PROMPT,
)
from src.llm.json_parser import parse_llm_json
from src.validation.schema_validator import validate_document


PROMPT_MAP = {
    "invoice": INVOICE_EXTRACTION_PROMPT,
    "bank_statement": BANK_STATEMENT_EXTRACTION_PROMPT,
}


def extract_document(document_text: str, document_type: str):
    """
    Extract structured data using Ollama and validate
    the result using the corresponding Pydantic schema.

    Returns:
        Validated InvoiceSchema or BankStatementSchema.
    """

    prompt_template = PROMPT_MAP.get(document_type)

    if prompt_template is None:
        raise ValueError(
            f"Unsupported document type: {document_type}"
        )

    prompt = prompt_template.format(
        document_text=document_text
    )

    client = OllamaClient()

    raw_response = client.generate(prompt)

    extracted_data = parse_llm_json(raw_response)

    response_type = extracted_data.get("document_type")

    if response_type != document_type:
        raise ValueError(
            f"Document type mismatch: expected {document_type}, "
            f"received {response_type}."
        )

    validated_document = validate_document(
        document_type,
        extracted_data,
    )

    return validated_document
