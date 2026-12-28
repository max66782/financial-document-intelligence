
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

import pymupdf


DATE_PATTERN = re.compile(r"\d{2}/\d{2}/\d{4}")

REQUIRED_HEADERS = {
    "date",
    "description",
    "debit",
    "credit",
    "balance",
}


def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from a digital PDF.

    Returns extracted text with page boundaries preserved.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    try:
        with pymupdf.open(path) as document:
            if document.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported.")

            page_texts = []

            for page_number, page in enumerate(document, start=1):
                text = page.get_text("text").strip()

                if text:
                    page_texts.append(
                        f"--- Page {page_number} ---\n{text}"
                    )

            extracted_text = "\n\n".join(page_texts)

            if not extracted_text:
                raise ValueError(
                    "No extractable text found. "
                    "The PDF may be scanned or image-based."
                )

            return extracted_text

    except (FileNotFoundError, ValueError):
        raise

    except Exception as exc:
        raise ValueError(
            f"Unable to read PDF: {exc}"
        ) from exc


def _find_table_columns(
    words: list,
) -> tuple[float, dict[str, tuple[float, float]]]:
    """
    Detect transaction table headers and derive column boundaries
    from their horizontal positions.
    """
    for word in words:
        if word[4].lower() != "date":
            continue

        header_y = word[1]

        headers = {
            item[4].lower(): (item[0] + item[2]) / 2
            for item in words
            if abs(item[1] - header_y) < 2
            and item[4].lower() in REQUIRED_HEADERS
        }

        if not REQUIRED_HEADERS.issubset(headers):
            continue

        positions = sorted(
            (position, name)
            for name, position in headers.items()
        )

        boundaries = {}

        for index, (position, name) in enumerate(positions):
            left = (
                (positions[index - 1][0] + position) / 2
                if index > 0
                else float("-inf")
            )

            right = (
                (position + positions[index + 1][0]) / 2
                if index < len(positions) - 1
                else float("inf")
            )

            boundaries[name] = (left, right)

        return header_y, boundaries

    raise ValueError("Transaction table header not found.")


def _parse_amount(value: str | None) -> Decimal | None:
    """Convert a formatted monetary value into Decimal."""
    if not value:
        return None

    try:
        return Decimal(
            value.replace(",", "").replace("₹", "").strip()
        )
    except InvalidOperation as exc:
        raise ValueError(
            f"Invalid transaction amount: {value}"
        ) from exc

def _extract_pipe_delimited_transactions(page_text: str) -> list[dict]:
    """Extract transactions from pipe-delimited bank statement tables."""

    transactions = []
    header_found = False

    for line in page_text.splitlines():
        line = line.strip()

        if not line:
            continue

        columns = [value.strip() for value in line.split("|")]

        if not header_found:
            normalized = [value.lower() for value in columns]

            if normalized == [
                "transaction date",
                "description",
                "debit",
                "credit",
                "balance",
            ]:
                header_found = True

            continue

        if len(columns) != 5:
            continue

        date_text, description, debit_text, credit_text, balance_text = columns

        try:
            transaction_date = datetime.strptime(
                date_text, "%d-%m-%Y"
            ).date()
        except ValueError:
            continue

        debit = _parse_amount(debit_text)
        credit = _parse_amount(credit_text)
        balance = _parse_amount(balance_text)

        if not description:
            raise ValueError("Transaction description is missing.")

        if debit is None and credit is None:
            raise ValueError(
                f"Transaction has no debit or credit amount: {description}"
            )

        if debit is not None and credit is not None:
            raise ValueError(
                f"Transaction has both debit and credit amounts: {description}"
            )

        if balance is None:
            raise ValueError(
                f"Transaction has no running balance: {description}"
            )

        transactions.append({
            "transaction_date": transaction_date,
            "description": description,
            "debit": debit,
            "credit": credit,
            "balance": balance,
        })

    return transactions


def extract_bank_transactions_from_pdf(
    file_path: str,
) -> list[dict]:
    """
    Extract transactions from compatible digital bank statements.

    Supports:
    1. Coordinate-based five-column tables.
    2. Pipe-delimited five-column tables.

    Opening and closing balance rows are excluded.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    transactions = []

    try:
        with pymupdf.open(path) as document:
            if document.is_encrypted:
                raise ValueError("Encrypted PDFs are not supported.")

            for page in document:
                words = page.get_text("words")
                page_transaction_start = len(transactions)

                try:
                    header_y, boundaries = _find_table_columns(words)

                except ValueError:
                    page_transactions = _extract_pipe_delimited_transactions(
                        page.get_text("text")
                    )
                    transactions.extend(page_transactions)
                    continue

                rows = {}

                for word in words:
                    x0, y0, _, _, text = word[:5]

                    if y0 <= header_y + 2:
                        continue

                    row_key = round(y0, 1)
                    rows.setdefault(row_key, []).append((x0, text))

                ordered_columns = sorted(
                    boundaries,
                    key=lambda name: boundaries[name][0],
                )

                for row_words in rows.values():
                    row_words.sort(key=lambda item: item[0])

                    columns = {
                        name: []
                        for name in REQUIRED_HEADERS
                    }

                    for x0, text in row_words:
                        for name in ordered_columns:
                            left, right = boundaries[name]

                            if left <= x0 < right:
                                columns[name].append(text)
                                break

                    date_text = " ".join(columns["date"])

                    if not DATE_PATTERN.fullmatch(date_text):
                        continue

                    description = " ".join(
                        columns["description"]
                    ).strip()

                    if description.lower() in {
                        "opening balance",
                        "closing balance",
                    }:
                        continue

                    if not description:
                        continue

                    debit = _parse_amount(" ".join(columns["debit"]))
                    credit = _parse_amount(" ".join(columns["credit"]))
                    balance = _parse_amount(" ".join(columns["balance"]))

                    if debit is None and credit is None:
                        raise ValueError(
                            f"Transaction has no debit or credit amount: {description}"
                        )

                    if balance is None:
                        raise ValueError(
                            f"Transaction has no running balance: {description}"
                        )

                    if debit is not None and credit is not None:
                        raise ValueError(
                            f"Transaction has both debit and credit amounts: {description}"
                        )

                    transactions.append(
                        {
                            "transaction_date": datetime.strptime(
                                date_text, "%d/%m/%Y"
                            ).date(),
                            "description": description,
                            "debit": debit,
                            "credit": credit,
                            "balance": balance,
                        }
                    )

                # Fallback only after coordinate parsing finishes.
                if len(transactions) == page_transaction_start:
                    page_transactions = _extract_pipe_delimited_transactions(
                        page.get_text("text")
                    )
                    transactions.extend(page_transactions)

        if not transactions:
            raise ValueError(
                "No bank transactions found in PDF."
            )

        return transactions

    except (FileNotFoundError, ValueError):
        raise

    except Exception as exc:
        raise ValueError(
            f"Unable to extract bank transactions: {exc}"
        ) from exc
