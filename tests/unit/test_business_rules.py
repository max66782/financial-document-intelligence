
from app.schemas.documents import InvoiceSchema
from src.validation.business_rules import validate_invoice_totals


def test_valid_invoice_total():
    invoice = InvoiceSchema(
        invoice_number="INV-001",
        subtotal="10000",
        tax="1800",
        total="11800",
    )

    assert validate_invoice_totals(invoice) == []


def test_invalid_invoice_total():
    invoice = InvoiceSchema(
        invoice_number="INV-002",
        subtotal="10000",
        tax="1800",
        total="12500",
    )

    errors = validate_invoice_totals(invoice)

    assert len(errors) == 1
    assert "Invoice total mismatch" in errors[0]


def test_invoice_with_missing_financial_fields():
    invoice = InvoiceSchema(
        invoice_number="INV-003",
        total="11800",
    )

    errors = validate_invoice_totals(invoice)

    assert len(errors) == 1
    assert "subtotal or tax is missing" in errors[0]


from app.schemas.documents import BankStatementSchema
from src.validation.business_rules import validate_bank_statement_balance


def test_valid_bank_statement_balance():
    statement = BankStatementSchema(
        bank_name="HDFC Bank",
        statement_start_date="2026-12-01",
        statement_end_date="2026-12-31",
        opening_balance="50000",
        closing_balance="62000",
        transactions=[
            {
                "transaction_date": "2026-12-05",
                "description": "Salary credit",
                "credit": "15000",
            },
            {
                "transaction_date": "2026-12-10",
                "description": "Rent payment",
                "debit": "3000",
            },
        ],
    )

    assert validate_bank_statement_balance(statement) == []


def test_invalid_bank_statement_balance():
    statement = BankStatementSchema(
        bank_name="HDFC Bank",
        statement_start_date="2026-12-01",
        statement_end_date="2026-12-31",
        opening_balance="50000",
        closing_balance="65000",
    )

    errors = validate_bank_statement_balance(statement)

    assert len(errors) == 1
    assert "Bank statement balance mismatch" in errors[0]
