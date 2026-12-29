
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

    cleaned_value = (
        value.strip()
        .replace(",", "")
        .replace("₹", "")
        .replace("$", "")
        .replace("€", "")
        .replace("£", "")
        .strip()
    )

    try:
        return Decimal(cleaned_value)
    except InvalidOperation as exc:
        raise ValueError(
            f"Invalid monetary amount: {value}"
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


# -------------------------------------------------------------------
# INVOICE EXTRACTION
# -------------------------------------------------------------------

INVOICE_SKU_PATTERN = re.compile(r"^[A-Z]{2}-\d{4}$")



def _find_invoice_table_layout(words: list) -> dict | None:
    """
    Detect invoice table headers and identify column positions.
    """

    header_rows = {}

    for word in words:
        y_position = round(word[1], 1)
        header_rows.setdefault(y_position, []).append(word)

    for y_position, row_words in header_rows.items():
        normalized = {
            word[4].lower().strip()
            for word in row_words
        }

        anchor_headers = {"sku", "item", "#"} & normalized

        has_description = "description" in normalized
        has_quantity = bool({"qty", "quantity"} & normalized)
        has_amount = bool({"amount", "total"} & normalized)

        has_unit_price = (
            "rate" in normalized
            or ("unit" in normalized and "price" in normalized)
        )

        if not (
            anchor_headers
            and has_description
            and has_quantity
            and has_unit_price
            and has_amount
        ):
            continue

        anchor_word = next(
            word for word in row_words
            if word[4].lower().strip() in anchor_headers
        )

        description_word = next(
            word for word in row_words
            if word[4].lower().strip() == "description"
        )

        quantity_word = next(
            word for word in row_words
            if word[4].lower().strip() in {"qty", "quantity"}
        )

        amount_word = next(
            word for word in row_words
            if word[4].lower().strip() in {"amount", "total"}
        )

        price_words = [
            word for word in row_words
            if word[4].lower().strip() in {"unit", "price", "rate"}
        ]

        if not price_words:
            continue

        price_center = (
            min(word[0] for word in price_words)
            + max(word[2] for word in price_words)
        ) / 2

        centers = [
            (anchor_word[0] + anchor_word[2]) / 2,
            (description_word[0] + description_word[2]) / 2,
            (quantity_word[0] + quantity_word[2]) / 2,
            price_center,
            (amount_word[0] + amount_word[2]) / 2,
        ]

        if centers != sorted(centers):
            continue

        return {
            "header_y": y_position,
            "description_start": description_word[0],
            "quantity_center": (
                quantity_word[0] + quantity_word[2]
            ) / 2,
            "quantity_price_boundary": (
                quantity_word[2] + min(w[0] for w in price_words)
            ) / 2,
            "price_amount_boundary": (
                max(w[2] for w in price_words) + amount_word[0]
            ) / 2,
            "anchor_start": anchor_word[0],
        }

    return None


def _extract_invoice_rows_from_page(words: list) -> list[dict]:
    """
    Extract invoice line items using header positions
    and row-specific quantity detection.
    """

    layout = _find_invoice_table_layout(words)

    if layout is None:
        return []

    header_y = layout["header_y"]
    row_groups = {}

    for word in words:
        y_position = round(word[1])

        if y_position <= header_y + 5:
            continue

        row_groups.setdefault(y_position, []).append(word)

    line_items = []

    for y_position in sorted(row_groups):
        row_words = sorted(
            row_groups[y_position],
            key=lambda word: word[0],
        )

        # Find the row identifier.
        anchor_words = [
            word for word in row_words
            if word[0] < layout["description_start"]
        ]

        if not anchor_words:
            continue

        # Identify potential quantity values.
        quantity_candidates = []

        for word in row_words:
            if not (
                layout["description_start"] <= word[0]
                < layout["quantity_price_boundary"]
            ):
                continue

            try:
                value = _parse_amount(word[4])
                if value is not None:
                    quantity_candidates.append((word, value))
            except ValueError:
                continue

        if not quantity_candidates:
            continue

        # The quantity should be closest to the Qty header.
        quantity_word, quantity = min(
            quantity_candidates,
            key=lambda candidate: abs(
                (candidate[0][0] + candidate[0][2]) / 2
                - layout["quantity_center"]
            ),
        )

        quantity_x = quantity_word[0]

        # Description includes every token before the quantity.
        description_words = [
            word for word in row_words
            if layout["description_start"] <= word[0] < quantity_x
        ]

        # Unit price and amount use their header-derived positions.
        price_words = [
            word for word in row_words
            if (
                layout["quantity_price_boundary"] <= word[0]
                < layout["price_amount_boundary"]
            )
        ]

        amount_words = [
            word for word in row_words
            if word[0] >= layout["price_amount_boundary"]
        ]

        if not description_words or not price_words or not amount_words:
            continue

        description = " ".join(
            word[4] for word in description_words
        ).strip()

        unit_price_text = " ".join(
            word[4] for word in price_words
        ).strip()

        amount_text = " ".join(
            word[4] for word in amount_words
        ).strip()

        try:
            unit_price = _parse_amount(unit_price_text)
            amount = _parse_amount(amount_text)

        except ValueError as exc:
            raise ValueError(
                f"Invalid invoice line-item values at row "
                f"position {y_position}: {exc}"
            ) from exc

        if not description or unit_price is None or amount is None:
            raise ValueError(
                f"Incomplete invoice line item at row "
                f"position {y_position}."
            )

        line_items.append({
            "description": description,
            "quantity": quantity,
            "unit_price": unit_price,
            "amount": amount,
        })

    return line_items


def extract_invoice_line_items_from_pdf(
    file_path: str,
) -> list[dict]:
    """
    Extract line items from digital invoices using
    header-driven coordinate parsing.

    Supported first-column headers:
    - SKU
    - Item
    - #

    Supports repeated table headers across pages.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"PDF not found: {file_path}"
        )

    line_items = []

    try:
        with pymupdf.open(path) as document:
            if document.is_encrypted:
                raise ValueError(
                    "Encrypted PDFs are not supported."
                )

            for page in document:
                words = page.get_text("words")

                page_items = _extract_invoice_rows_from_page(
                    words
                )

                line_items.extend(page_items)

        if not line_items:
            raise ValueError(
                "No supported invoice line-item table found."
            )

        return line_items

    except (FileNotFoundError, ValueError):
        raise

    except Exception as exc:
        raise ValueError(
            f"Unable to extract invoice line items: {exc}"
        ) from exc


def has_invoice_line_item_table(file_path: str) -> bool:
    """
    Check whether a PDF contains a supported invoice table
    with at least one extractable line item.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"PDF not found: {file_path}"
        )

    with pymupdf.open(path) as document:
        if document.is_encrypted:
            raise ValueError(
                "Encrypted PDFs are not supported."
            )

        for page in document:
            words = page.get_text("words")

            if _find_invoice_table_layout(words) is None:
                continue

            if _extract_invoice_rows_from_page(words):
                return True

    return False


def has_invoice_table_indicators(file_path: str) -> bool:
    """
    Detect invoice line-item tables using common column headers.

    Supports multi-word headers such as 'Unit Price', which
    PyMuPDF may extract as separate words.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {file_path}")

    with pymupdf.open(path) as document:
        if document.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")

        for page in document:
            words = page.get_text("words")

            header_rows = {}

            for word in words:
                y_position = round(word[1])
                header_rows.setdefault(y_position, []).append(
                    word[4].lower().strip()
                )

            for row_words in header_rows.values():
                normalized = set(row_words)

                has_description = "description" in normalized
                has_quantity = bool(
                    {"qty", "quantity"} & normalized
                )

                has_price = (
                    "rate" in normalized
                    or "unit price" in normalized
                    or (
                        "unit" in normalized
                        and "price" in normalized
                    )
                )

                has_amount = bool(
                    {"amount", "total"} & normalized
                )

                if (
                    has_description
                    and has_quantity
                    and has_price
                    and has_amount
                ):
                    return True

    return False
