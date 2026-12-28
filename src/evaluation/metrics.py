
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any


def normalize_value(value: Any) -> Any:
    """Normalize values before comparison."""

    if value is None:
        return None

    if isinstance(value, bool):
        return value

    if isinstance(value, (int, float, Decimal)):
        return Decimal(str(value))

    if isinstance(value, str):
        value = value.strip()

        try:
            return Decimal(value)
        except InvalidOperation:
            return value

    return value


def flatten_fields(data: dict, prefix: str = "") -> dict:
    """Flatten nested dictionaries and lists into field paths."""

    flattened = {}

    for key, value in data.items():
        field_name = f"{prefix}.{key}" if prefix else key

        if isinstance(value, dict):
            flattened.update(
                flatten_fields(value, field_name)
            )

        elif isinstance(value, list):
            for index, item in enumerate(value):
                if isinstance(item, dict):
                    flattened.update(
                        flatten_fields(
                            item,
                            f"{field_name}[{index}]",
                        )
                    )
                else:
                    flattened[f"{field_name}[{index}]"] = item

        else:
            flattened[field_name] = value

    return flattened


def transaction_key(transaction: dict) -> tuple:
    """Create a transaction matching key."""

    return (
        normalize_value(transaction.get("transaction_date")),
        normalize_value(transaction.get("description")),
    )


def transaction_match_score(
    extracted: dict,
    expected: dict,
) -> int:
    """Count matching transaction fields, excluding the matching key."""

    key_fields = {"transaction_date", "description"}
    score = 0

    for field, expected_value in expected.items():
        if field in key_fields:
            continue

        actual_value = extracted.get(field)

        if normalize_value(actual_value) == normalize_value(expected_value):
            score += 1

    return score


def align_transactions(
    extracted: dict,
    ground_truth: dict,
) -> tuple[dict, list]:
    """Match transactions by date, description and remaining field similarity."""

    extracted = dict(extracted)

    actual_transactions = extracted.get("transactions", [])
    expected_transactions = ground_truth.get("transactions", [])

    transaction_map = defaultdict(list)

    for transaction in actual_transactions:
        transaction_map[transaction_key(transaction)].append(
            transaction
        )

    aligned_transactions = []

    for expected in expected_transactions:
        key = transaction_key(expected)
        candidates = transaction_map[key]

        if candidates:
            best_index = max(
                range(len(candidates)),
                key=lambda index: transaction_match_score(
                    candidates[index],
                    expected,
                ),
            )

            matched = candidates.pop(best_index)
            aligned_transactions.append(matched)

        else:
            aligned_transactions.append({})

    extra_transactions = [
        transaction
        for remaining in transaction_map.values()
        for transaction in remaining
    ]

    extracted["transactions"] = aligned_transactions

    return extracted, extra_transactions


def evaluate_fields(
    extracted: dict,
    ground_truth: dict,
) -> dict:
    """Evaluate extracted fields against labelled ground truth."""

    extracted, extra_transactions = align_transactions(
        extracted,
        ground_truth,
    )

    extracted_fields = flatten_fields(extracted)
    expected_fields = flatten_fields(ground_truth)

    # Penalize unexpected extracted transactions.
    for index, transaction in enumerate(extra_transactions):
        extra_fields = flatten_fields(
            transaction,
            f"extra_transactions[{index}]",
        )

        for field, actual_value in extra_fields.items():
            expected_fields[field] = None
            extracted_fields[field] = actual_value

    total_fields = len(expected_fields)
    correct_fields = 0
    populated_fields = 0

    required_fields = sum(
        1
        for value in expected_fields.values()
        if value is not None
    )

    field_results = {}

    for field, expected_value in expected_fields.items():
        actual_value = extracted_fields.get(field)

        is_populated = (
            actual_value is not None
            and actual_value != ""
        )

        if expected_value is not None and is_populated:
            populated_fields += 1

        is_correct = (
            normalize_value(actual_value)
            == normalize_value(expected_value)
        )

        if is_correct:
            correct_fields += 1

        field_results[field] = {
            "expected": expected_value,
            "actual": actual_value,
            "correct": is_correct,
        }

    accuracy = (
        correct_fields / total_fields
        if total_fields
        else 0.0
    )

    completeness = (
        populated_fields / required_fields
        if required_fields
        else 0.0
    )

    return {
        "total_fields": total_fields,
        "correct_fields": correct_fields,
        "populated_fields": populated_fields,
        "field_accuracy": round(accuracy, 4),
        "field_completeness": round(completeness, 4),
        "field_results": field_results,
    }
