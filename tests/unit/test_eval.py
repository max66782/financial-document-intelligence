
from src.evaluation.eval import calculate_false_acceptance_metrics


def test_detects_false_acceptance():
    results = [
        {
            "expected_processing_status": "review_required",
            "processing_status": "passed",
        }
    ]

    metrics = calculate_false_acceptance_metrics(results)

    assert metrics["expected_review_documents"] == 1
    assert metrics["false_acceptances"] == 1
    assert metrics["false_acceptance_rate"] == 1.0


def test_no_false_acceptance_when_document_is_reviewed():
    results = [
        {
            "expected_processing_status": "review_required",
            "processing_status": "review_required",
        }
    ]

    metrics = calculate_false_acceptance_metrics(results)

    assert metrics["false_acceptances"] == 0
    assert metrics["false_acceptance_rate"] == 0.0


def test_false_acceptance_rate_with_mixed_documents():
    results = [
        {
            "expected_processing_status": "review_required",
            "processing_status": "passed",
        },
        {
            "expected_processing_status": "review_required",
            "processing_status": "review_required",
        },
        {
            "expected_processing_status": "passed",
            "processing_status": "passed",
        },
    ]

    metrics = calculate_false_acceptance_metrics(results)

    assert metrics["expected_review_documents"] == 2
    assert metrics["false_acceptances"] == 1
    assert metrics["false_acceptance_rate"] == 0.5
