
import json
from pathlib import Path

from app.schemas.documents import (
    InvoiceSchema,
    BankStatementSchema,
)

from src.services.document_pipeline import (
    extract_and_validate_document,
)

from src.evaluation.metrics import evaluate_fields


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GROUND_TRUTH_PATH = (
    PROJECT_ROOT / "data/evaluation/ground_truth.json"
)

SYNTHETIC_DATASETS = [
    {
        "ground_truth": (
            PROJECT_ROOT
            / "data/evaluation/synthetic_invoice_ground_truth.json"
        ),
        "pdf_directory": (
            PROJECT_ROOT / "data/evaluation/synthetic_invoices"
        ),
    },
    {
        "ground_truth": (
            PROJECT_ROOT
            / "data/evaluation/synthetic_bank_statement_ground_truth.json"
        ),
        "pdf_directory": (
            PROJECT_ROOT / "data/evaluation/synthetic_bank_statements"
        ),
    },
]

FIXTURE_DIRECTORY = PROJECT_ROOT / "tests/fixtures"

EXPECTED_SCHEMA_MAP = {
    "invoice": InvoiceSchema,
    "bank_statement": BankStatementSchema,
}


def load_json(file_path: Path):
    """Load JSON data from a file."""

    if not file_path.exists():
        raise FileNotFoundError(
            f"Ground truth file not found: {file_path}"
        )

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_ground_truth(file_path: Path = GROUND_TRUTH_PATH) -> list[dict]:
    """Load the original labelled documents."""

    data = load_json(file_path)
    documents = data.get("documents") if isinstance(data, dict) else None

    if not isinstance(documents, list) or not documents:
        raise ValueError(
            "Ground truth must contain a non-empty documents list."
        )

    return documents


def load_all_ground_truth() -> list[dict]:
    """Combine original and synthetic evaluation datasets."""

    documents = []

    # Original labelled examples.
    for record in load_ground_truth():
        documents.append({
            **record,
            "pdf_path": FIXTURE_DIRECTORY / record["file_name"],
        })

    # Synthetic labelled examples.
    for dataset in SYNTHETIC_DATASETS:
        records = load_json(dataset["ground_truth"])

        if not isinstance(records, list) or not records:
            raise ValueError(
                f"Invalid synthetic ground truth: {dataset['ground_truth']}"
            )

        for record in records:
            documents.append({
                **record,
                "pdf_path": (
                    dataset["pdf_directory"] / record["file_name"]
                ),
            })

    return documents


def validate_extracted_schema(
    document_type: str,
    extracted_data: dict,
) -> bool:
    """Check whether extracted data passes its expected Pydantic schema."""

    schema = EXPECTED_SCHEMA_MAP.get(document_type)

    if schema is None:
        return False

    try:
        schema.model_validate(extracted_data)
        return True
    except Exception:
        return False


def evaluate_document(document_record: dict) -> dict:
    """Extract and evaluate one labelled document."""

    file_path = document_record.get("pdf_path")

    if file_path is None:
        file_path = FIXTURE_DIRECTORY / document_record["file_name"]

    result = extract_and_validate_document(str(file_path))

    expected_status = document_record["expected_processing_status"]

    decision_correct = (
        result["status"] == expected_status
    )

    extracted_data = result["document"].model_dump(mode="json")
    expected_data = document_record["ground_truth"]

    metrics = evaluate_fields(
        extracted_data,
        expected_data,
    )

    schema_valid = validate_extracted_schema(
        document_record["document_type"],
        extracted_data,
    )

    document_exact_match = (
        metrics["field_accuracy"] == 1.0
        and metrics["field_completeness"] == 1.0
    )

    return {
        "file_name": document_record["file_name"],
        "document_type": document_record["document_type"],
        "processing_status": result["status"],
        "expected_processing_status": expected_status,
        "decision_correct": decision_correct,
        "field_accuracy": metrics["field_accuracy"],
        "field_completeness": metrics["field_completeness"],
        "total_fields": metrics["total_fields"],
        "correct_fields": metrics["correct_fields"],
        "schema_valid": schema_valid,
        "schema_status": "valid" if schema_valid else "invalid",
        "document_exact_match": document_exact_match,
    }


def calculate_false_acceptance_metrics(results: list[dict]) -> dict:
    """Calculate false acceptances among documents expected to require review."""

    expected_review_documents = sum(
        1
        for result in results
        if result["expected_processing_status"] == "review_required"
    )

    false_acceptances = sum(
        1
        for result in results
        if (
            result["expected_processing_status"] == "review_required"
            and result["processing_status"] == "passed"
        )
    )

    false_acceptance_rate = (
        false_acceptances / expected_review_documents
        if expected_review_documents
        else 0.0
    )

    return {
        "expected_review_documents": expected_review_documents,
        "false_acceptances": false_acceptances,
        "false_acceptance_rate": round(false_acceptance_rate, 4),
    }


def run_evaluation() -> dict:
    """Evaluate all original and synthetic labelled documents."""

    documents = load_all_ground_truth()

    results = [
        evaluate_document(document)
        for document in documents
    ]

    total_fields = sum(
        result["total_fields"]
        for result in results
    )

    correct_fields = sum(
        result["correct_fields"]
        for result in results
    )

    overall_accuracy = (
        correct_fields / total_fields
        if total_fields
        else 0.0
    )

    valid_documents = sum(
        1
        for result in results
        if result["schema_valid"]
    )

    schema_validity_rate = (
        valid_documents / len(results)
        if results
        else 0.0
    )

    exact_match_documents = sum(
        1
        for result in results
        if result["document_exact_match"]
    )

    document_exact_match_rate = (
        exact_match_documents / len(results)
        if results
        else 0.0
    )

    review_required_documents = sum(
        1
        for result in results
        if result["processing_status"] == "review_required"
    )

    review_rate = (
        review_required_documents / len(results)
        if results
        else 0.0
    )

    correct_decisions = sum(
        1
        for result in results
        if result["decision_correct"]
    )

    decision_accuracy = (
        correct_decisions / len(results)
        if results
        else 0.0
    )

    false_acceptance_metrics = calculate_false_acceptance_metrics(
        results
    )

    return {
        "documents_evaluated": len(results),
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "overall_field_accuracy": round(overall_accuracy, 4),
        "schema_valid_documents": valid_documents,
        "schema_validity_rate": round(schema_validity_rate, 4),
        "exact_match_documents": exact_match_documents,
        "document_exact_match_rate": round(
            document_exact_match_rate, 4
        ),
        "review_required_documents": review_required_documents,
        "review_rate": round(review_rate, 4),
        "correct_decisions": correct_decisions,
        "decision_accuracy": round(decision_accuracy, 4),
        "document_results": results,
        **false_acceptance_metrics,
    }
