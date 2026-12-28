
import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "evaluation" / "synthetic_invoices"
GROUND_TRUTH_PATH = PROJECT_ROOT / "data" / "evaluation" / "synthetic_invoice_ground_truth.json"

RANDOM_SEED = 42
NUMBER_OF_INVOICES = 10

VENDORS = [
    "ABC Technologies Pvt Ltd",
    "Northstar Consulting LLP",
    "Bluewave Digital Services",
    "Vertex Office Solutions",
    "Pioneer Business Systems",
]

CUSTOMERS = [
    "XYZ Financial Services",
    "Apex Retail India",
    "Summit Healthcare Pvt Ltd",
    "Greenfield Logistics",
    "Urban Edge Solutions",
]

CURRENCIES = ["INR", "INR", "INR", "USD"]

TAX_RATES = {
    "INR": Decimal("0.18"),
    "USD": Decimal("0.10"),
}


def random_date(start: date, end: date) -> date:
    days = (end - start).days
    return start + timedelta(days=random.randint(0, days))


def generate_invoice(index: int) -> dict:
    invoice_date = random_date(date(2026, 1, 1), date(2026, 12, 31))
    due_date = invoice_date + timedelta(days=random.choice([15, 30, 45]))

    vendor = random.choice(VENDORS)
    customer = random.choice(CUSTOMERS)
    currency = random.choice(CURRENCIES)

    subtotal = Decimal(random.randrange(1000, 50001, 100))
    tax = (subtotal * TAX_RATES[currency]).quantize(Decimal("0.01"))
    correct_total = subtotal + tax

    # Every fourth invoice contains an intentional total mismatch.
    is_invalid = index % 4 == 0

    declared_total = (
        correct_total + Decimal("500.00")
        if is_invalid
        else correct_total
    )

    invoice_number = f"SYN-INV-2026-{index:03d}"

    return {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "due_date": due_date,
        "vendor_name": vendor,
        "customer_name": customer,
        "currency": currency,
        "subtotal": subtotal,
        "tax": tax,
        "total": declared_total,
        "expected_processing_status": (
            "review_required" if is_invalid else "passed"
        ),
    }


def create_invoice_pdf(invoice: dict, output_path: Path) -> None:
    pdf = canvas.Canvas(str(output_path), pagesize=A4)

    pdf.setTitle(invoice["invoice_number"])

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(50, 790, "TAX INVOICE")

    pdf.setFont("Helvetica", 11)

    lines = [
        f"Invoice Number: {invoice['invoice_number']}",
        f"Invoice Date: {invoice['invoice_date'].strftime('%d %b %Y')}",
        f"Payment Due Date: {invoice['due_date'].strftime('%d %b %Y')}",
        "",
        f"Vendor: {invoice['vendor_name']}",
        f"Customer: {invoice['customer_name']}",
        f"Currency: {invoice['currency']}",
        "",
        f"Subtotal: {invoice['subtotal']:.2f}",
        f"GST / Tax: {invoice['tax']:.2f}",
        f"Total Amount: {invoice['total']:.2f}",
    ]

    y = 740
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 30

    pdf.save()


def main() -> None:
    random.seed(RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ground_truth_records = []

    for index in range(1, NUMBER_OF_INVOICES + 1):
        invoice = generate_invoice(index)

        file_name = f"synthetic_invoice_{index:03d}.pdf"
        output_path = OUTPUT_DIR / file_name

        create_invoice_pdf(invoice, output_path)

        ground_truth = {
            key: str(value) if isinstance(value, (date, Decimal)) else value
            for key, value in invoice.items()
            if key != "expected_processing_status"
        }

        ground_truth_records.append({
            "file_name": file_name,
            "document_type": "invoice",
            "expected_processing_status": invoice[
                "expected_processing_status"
            ],
            "ground_truth": ground_truth,
        })

    with GROUND_TRUTH_PATH.open("w", encoding="utf-8") as file:
        json.dump(ground_truth_records, file, indent=4)

    print(f"Generated {NUMBER_OF_INVOICES} synthetic invoices.")
    print(f"PDF directory: {OUTPUT_DIR}")
    print(f"Ground truth: {GROUND_TRUTH_PATH}")
    print(
        "Expected review-required invoices:",
        sum(
            record["expected_processing_status"] == "review_required"
            for record in ground_truth_records
        ),
    )


if __name__ == "__main__":
    main()
