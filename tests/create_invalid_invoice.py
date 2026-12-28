
import pymupdf
from pathlib import Path


output_path = Path("tests/fixtures/sample_invalid_invoice.pdf")

document = pymupdf.open()
page = document.new_page()

invoice_text = """
TAX INVOICE

Invoice Number: INV-2026-002
Invoice Date: 28-12-2026

Vendor: ABC Technologies Pvt Ltd
Customer: XYZ Financial Services

Currency: INR

Subtotal: 10000.00
GST: 1800.00
Total Amount: 12500.00

Payment Due Date: 15-01-2027
"""

page.insert_text(
    (72, 72),
    invoice_text,
    fontsize=12,
)

document.save(output_path)
document.close()

print(f"Invalid sample invoice created: {output_path}")
