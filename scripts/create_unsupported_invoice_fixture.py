
from pathlib import Path

import pymupdf


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = (
    PROJECT_ROOT
    / "tests"
    / "fixtures"
    / "sample_invoice_unsupported_layout.pdf"
)


def main():
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)

    page.insert_text((50, 60), "TAX INVOICE", fontsize=18)
    page.insert_text((50, 90), "Invoice Number: INV-2026-099")

    # Unsupported table layout: no SKU column.
    headers = [
        (50, "Product"),
        (130, "Description"),
        (350, "Quantity"),
        (420, "Rate"),
        (500, "Total"),
    ]

    for x, text in headers:
        page.insert_text((x, 150), text, fontsize=10)

    rows = [
        ("1", "Office Chair", "2", "2500.00", "5000.00"),
        ("2", "Desk Lamp", "1", "1200.00", "1200.00"),
    ]

    for index, row in enumerate(rows):
        y = 180 + index * 30

        for (x, _), value in zip(headers, row):
            page.insert_text((x, y), value, fontsize=10)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT_PATH)
    document.close()

    print(f"Created fixture: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
