
import json
from pathlib import Path

from src.evaluation.eval import (
    load_json,
    evaluate_document,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

GROUND_TRUTH_PATH = (
    PROJECT_ROOT / "data/evaluation/external_invoice_ground_truth.json"
)

PDF_DIRECTORY = (
    PROJECT_ROOT / "data/evaluation/real_world/invoices"
)


def run_external_evaluation() -> dict:
    """Evaluate external invoice PDFs separately from synthetic datasets."""

    data = load_json(GROUND_TRUTH_PATH)
    records = data.get("documents")

    if not isinstance(records, list) or not records:
        raise ValueError(
            "External ground truth must contain a non-empty documents list."
        )

    results = []

    for record in records:
        pdf_path = PDF_DIRECTORY / record["file_name"]

        if not pdf_path.exists():
            raise FileNotFoundError(
                f"External PDF not found: {pdf_path}"
            )

        results.append(
            evaluate_document({
                **record,
                "pdf_path": pdf_path,
            })
        )

    total_fields = sum(
        result["total_fields"] for result in results
    )

    correct_fields = sum(
        result["correct_fields"] for result in results
    )

    return {
        "evaluation_type": "external_invoice",
        "documents_evaluated": len(results),
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "field_accuracy": round(
            correct_fields / total_fields if total_fields else 0.0,
            4,
        ),
        "schema_validity_rate": round(
            sum(result["schema_valid"] for result in results)
            / len(results),
            4,
        ),
        "exact_match_rate": round(
            sum(result["document_exact_match"] for result in results)
            / len(results),
            4,
        ),
        "decision_accuracy": round(
            sum(result["decision_correct"] for result in results)
            / len(results),
            4,
        ),
        "document_results": results,
    }


if __name__ == "__main__":
    report = run_external_evaluation()
    print(json.dumps(report, indent=2))
