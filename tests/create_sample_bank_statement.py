
import pymupdf
from pathlib import Path

output_path = Path("tests/fixtures/sample_bank_statement.pdf")

document = pymupdf.open()
page = document.new_page()

statement_text = """
HDFC BANK
BANK STATEMENT

Account Holder: Rahul Sharma
Account Number: XXXX XXXX 1234

Statement Period: 01-12-2026 to 31-12-2026

Opening Balance: 50000.00
Closing Balance: 62000.00

Transaction Date | Description | Debit | Credit | Balance

05-12-2026 | Salary Credit | | 15000.00 | 65000.00
10-12-2026 | Rent Payment | 3000.00 | | 62000.00

"""

page.insert_text(
    (72, 72),
    statement_text,
    fontsize=11,
)

document.save(output_path)
document.close()

print(f"Sample bank statement created: {output_path}")
