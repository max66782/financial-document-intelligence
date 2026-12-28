
import json
import random
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "evaluation" / "synthetic_bank_statements"
GROUND_TRUTH_PATH = (
    PROJECT_ROOT / "data" / "evaluation" / "synthetic_bank_statement_ground_truth.json"
)

RANDOM_SEED = 84
NUMBER_OF_STATEMENTS = 10

ACCOUNT_HOLDERS = [
    "Aarav Sharma",
    "Priya Verma",
    "Rahul Mehta",
    "Ananya Singh",
    "Rohan Gupta",
    "Neha Kapoor",
    "Vikram Patel",
    "Ishita Rao",
    "Karan Malhotra",
    "Meera Nair",
]

BANK_NAMES = [
    "HDFC BANK",
    "ICICI BANK",
    "STATE BANK OF INDIA",
    "AXIS BANK",
    "KOTAK MAHINDRA BANK",
]

TRANSACTION_TEMPLATES = [
    ("Salary Credit", "credit", Decimal("25000")),
    ("Rent Payment", "debit", Decimal("8000")),
    ("Grocery Shopping", "debit", Decimal("2500")),
    ("Electricity Bill", "debit", Decimal("1800")),
    ("Online Shopping", "debit", Decimal("3200")),
    ("Freelance Payment", "credit", Decimal("5000")),
    ("Mobile Bill", "debit", Decimal("700")),
    ("Restaurant Payment", "debit", Decimal("1200")),
    ("Insurance Premium", "debit", Decimal("2200")),
]


def generate_statement(index: int) -> dict:
    holder = ACCOUNT_HOLDERS[index - 1]
    bank = BANK_NAMES[(index - 1) % len(BANK_NAMES)]

    month = (index - 1) % 12 + 1
    year = 2026

    start_date = date(year, month, 1)

    if month == 12:
        end_date = date(year, 12, 31)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)

    opening_balance = Decimal(random.randrange(20000, 100001, 1000))
    running_balance = opening_balance

    selected_transactions = random.sample(
        TRANSACTION_TEMPLATES,
        k=random.randint(3, 6),
    )

    transactions = []

    for transaction_index, (description, transaction_type, amount) in enumerate(
        selected_transactions,
        start=1,
    ):
        transaction_date = start_date + timedelta(days=transaction_index * 3)

        debit = amount if transaction_type == "debit" else None
        credit = amount if transaction_type == "credit" else None

        if debit is not None:
            running_balance -= debit
        else:
            running_balance += credit

        transactions.append({
            "transaction_date": transaction_date,
            "description": description,
            "debit": debit,
            "credit": credit,
            "balance": running_balance,
        })

    correct_closing_balance = running_balance

    # Statements 4 and 8 have intentionally incorrect closing balances.
    is_invalid = index in (4, 8)

    declared_closing_balance = (
        correct_closing_balance + Decimal("1000.00")
        if is_invalid
        else correct_closing_balance
    )

    return {
        "bank_name": bank,
        "account_holder": holder,
        "account_number_masked": f"XXXX XXXX {1000 + index:04d}",
        "statement_start_date": start_date,
        "statement_end_date": end_date,
        "opening_balance": opening_balance,
        "closing_balance": declared_closing_balance,
        "transactions": transactions,
        "expected_processing_status": (
            "review_required" if is_invalid else "passed"
        ),
    }



def create_statement_pdf(statement: dict, output_path: Path) -> None:
    pdf = canvas.Canvas(str(output_path), pagesize=A4)
    pdf.setTitle("Bank Statement")

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(45, 795, statement["bank_name"])

    pdf.setFont("Helvetica-Bold", 15)
    pdf.drawString(45, 765, "BANK STATEMENT")

    pdf.setFont("Helvetica", 10)

    lines = [
        f"Account Holder: {statement['account_holder']}",
        f"Account Number: {statement['account_number_masked']}",
        (
            "Statement Period: "
            f"{statement['statement_start_date'].strftime('%d-%m-%Y')} "
            f"to {statement['statement_end_date'].strftime('%d-%m-%Y')}"
        ),
        "",
        f"Opening Balance: {statement['opening_balance']:.2f}",
        "",
        "TRANSACTION DETAILS",
    ]

    y = 720

    for line in lines:
        pdf.drawString(45, y, line)
        y -= 22

    pdf.setFont("Helvetica-Bold", 9)
    pdf.drawString(
        45,
        y,
        "Date | Description | Debit | Credit | Running Balance",
    )
    y -= 20

    pdf.setFont("Helvetica", 8)

    for transaction in statement["transactions"]:
        if y < 90:
            pdf.showPage()
            pdf.setFont("Helvetica", 8)
            y = 780

        debit = (
            f"{transaction['debit']:.2f}"
            if transaction["debit"] is not None
            else "None"
        )

        credit = (
            f"{transaction['credit']:.2f}"
            if transaction["credit"] is not None
            else "None"
        )

        line = (
            f"{transaction['transaction_date'].strftime('%d-%m-%Y')} | "
            f"{transaction['description']} | "
            f"Debit: {debit} | "
            f"Credit: {credit} | "
            f"Balance: {transaction['balance']:.2f}"
        )

        pdf.drawString(45, y, line)
        y -= 25

    y -= 15
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(
        45,
        y,
        f"Closing Balance: {statement['closing_balance']:.2f}",
    )

    pdf.save()

def serialize_value(value):
    if isinstance(value, (date, Decimal)):
        return str(value)
    return value


def main() -> None:
    random.seed(RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    ground_truth_records = []

    for index in range(1, NUMBER_OF_STATEMENTS + 1):
        statement = generate_statement(index)

        file_name = f"synthetic_bank_statement_{index:03d}.pdf"
        output_path = OUTPUT_DIR / file_name

        create_statement_pdf(statement, output_path)

        ground_truth = {
            key: (
                [ 
                    {k: serialize_value(v) for k, v in transaction.items()}
                    for transaction in value
                ]
                if key == "transactions"
                else serialize_value(value)
            )
            for key, value in statement.items()
            if key != "expected_processing_status"
        }

        ground_truth_records.append({
            "file_name": file_name,
            "document_type": "bank_statement",
            "expected_processing_status": statement[
                "expected_processing_status"
            ],
            "ground_truth": ground_truth,
        })

    with GROUND_TRUTH_PATH.open("w", encoding="utf-8") as file:
        json.dump(ground_truth_records, file, indent=4)

    review_count = sum(
        record["expected_processing_status"] == "review_required"
        for record in ground_truth_records
    )

    print(f"Generated {NUMBER_OF_STATEMENTS} synthetic bank statements.")
    print(f"PDF directory: {OUTPUT_DIR}")
    print(f"Ground truth: {GROUND_TRUTH_PATH}")
    print(f"Expected review-required statements: {review_count}")


if __name__ == "__main__":
    main()
