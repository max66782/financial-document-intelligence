from src.evaluation.metrics import (
    normalize_value,
    evaluate_fields,
)


def test_numeric_normalization():
    assert normalize_value("100.00") == normalize_value(100.0)


def test_string_normalization():
    assert normalize_value(" INV-001 ") == "INV-001"


def test_field_accuracy():
    extracted = {
        "invoice_number": "INV-001",
        "total": "100.00",
    }

    ground_truth = {
        "invoice_number": "INV-001",
        "total": "100.00",
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 1.0
    assert result["field_completeness"] == 1.0


def test_field_completeness_with_missing_value():
    extracted = {
        "invoice_number": "INV-001",
        "total": None,
    }

    ground_truth = {
        "invoice_number": "INV-001",
        "total": "100.00",
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 0.5
    assert result["field_completeness"] == 0.5


def test_field_accuracy_with_incorrect_value():
    extracted = {
        "invoice_number": "INV-001",
        "total": "150.00",
    }

    ground_truth = {
        "invoice_number": "INV-001",
        "total": "100.00",
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 0.5

def test_nested_transaction_evaluation():
    extracted = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": 15000.0,
                "debit": None,
                "balance": 65000.0,
            },
            {
                "transaction_date": "2026-12-10",
                "description": "Rent Payment",
                "debit": 3000.0,
                "credit": None,
                "balance": 62000.0,
            },
        ],
    }

    ground_truth = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            },
            {
                "transaction_date": "2026-12-10",
                "description": "Rent Payment",
                "debit": "3000.00",
                "credit": None,
                "balance": "62000.00",
            },
        ],
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 1.0
    assert result["field_completeness"] == 1.0
    assert result["total_fields"] == 11

def test_missing_transaction_reduces_accuracy_and_completeness():
    extracted = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            }
        ],
    }

    ground_truth = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            },
            {
                "transaction_date": "2026-12-10",
                "description": "Rent Payment",
                "debit": "3000.00",
                "credit": None,
                "balance": "62000.00",
            },
        ],
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] < 1.0
    assert result["field_completeness"] < 1.0
    assert result["field_results"]["transactions[1].description"]["actual"] is None

def test_transaction_order_does_not_affect_accuracy():
    ground_truth = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            },
            {
                "transaction_date": "2026-12-10",
                "description": "Rent Payment",
                "debit": "3000.00",
                "credit": None,
                "balance": "62000.00",
            },
        ],
    }

    extracted = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-10",
                "description": "Rent Payment",
                "debit": "3000.00",
                "credit": None,
                "balance": "62000.00",
            },
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            },
        ],
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 1.0
    assert result["field_completeness"] == 1.0

def test_extra_transaction_reduces_accuracy():
    ground_truth = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            }
        ],
    }

    extracted = {
        "bank_name": "HDFC BANK",
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "Salary Credit",
                "credit": "15000.00",
                "debit": None,
                "balance": "65000.00",
            },
            {
                "transaction_date": "2026-12-15",
                "description": "Unverified Payment",
                "debit": "5000.00",
                "credit": None,
                "balance": "60000.00",
            },
        ],
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] < 1.0

def test_duplicate_transaction_keys_are_matched_correctly():
    ground_truth = {
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "UPI Payment",
                "debit": "500.00",
                "credit": None,
                "balance": "9500.00",
            },
            {
                "transaction_date": "2026-12-05",
                "description": "UPI Payment",
                "debit": "700.00",
                "credit": None,
                "balance": "8800.00",
            },
        ],
    }

    extracted = {
        "transactions": [
            {
                "transaction_date": "2026-12-05",
                "description": "UPI Payment",
                "debit": "700.00",
                "credit": None,
                "balance": "8800.00",
            },
            {
                "transaction_date": "2026-12-05",
                "description": "UPI Payment",
                "debit": "500.00",
                "credit": None,
                "balance": "9500.00",
            },
        ],
    }

    result = evaluate_fields(extracted, ground_truth)

    assert result["field_accuracy"] == 1.0
    assert result["field_completeness"] == 1.0