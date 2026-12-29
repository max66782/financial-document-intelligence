
from pathlib import Path

import pymupdf


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = PROJECT_ROOT / "tests" / "fixtures" / "sample_invoice_with_line_items.pdf"


def main():
    document = pymupdf.open()
    page = document.new_page(width=595, height=842)

    # Table headers
    page.insert_text((50, 50), "TAX INVOICE", fontsize=18)
    page.insert_text((50, 80), "Invoice Number: INV-2026-100")
    page.insert_text((50, 100), "SKU", fontsize=10)
    page.insert_text((150, 100), "Description", fontsize=10)
    page.insert_text((360, 100), "Qty", fontsize=10)
    page.insert_text((430, 100), "Unit Price", fontsize=10)
    page.insert_text((500, 100), "Amount", fontsize=10)

    # Two deterministic line items
    rows = [
        ("AB-1001", "Laptop Stand", "2", "750.00", "1500.00"),
        ("CD-2002", "Wireless Keyboard", "1", "1200.00", "1200.00"),
    ]

    y_positions = [130, 160]

    for row, y in zip(rows, y_positions):
        sku, description, quantity, unit_price, amount = row

        page.insert_text((50, y), sku, fontsize=10)
        page.insert_text((150, y), description, fontsize=10)
        page.insert_text((360, y), quantity, fontsize=10)
        page.insert_text((430, y), unit_price, fontsize=10)
        page.insert_text((500, y), amount, fontsize=10)
    # Invoice financial summary
    page.insert_text((350, 210), "Subtotal: 2700.00", fontsize=10)
    page.insert_text((350, 230), "Tax: 486.00", fontsize=10)
    page.insert_text((350, 250), "Total: 3186.00", fontsize=10)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUTPUT_PATH)
    document.close()

    print(f"Created fixture: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
