
from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class InvoiceLineItem(BaseModel):
    description: str
    quantity: Optional[Decimal] = None
    unit_price: Optional[Decimal] = None
    amount: Optional[Decimal] = None


class InvoiceSchema(BaseModel):
    document_type: str = "invoice"
    invoice_number: str
    invoice_date: Optional[date] = None
    due_date: Optional[date] = None
    vendor_name: Optional[str] = None
    customer_name: Optional[str] = None
    currency: Optional[str] = None
    subtotal: Optional[Decimal] = None
    tax: Optional[Decimal] = None
    total: Decimal
    line_items: list[InvoiceLineItem] = Field(default_factory=list)


class BankTransaction(BaseModel):
    transaction_date: date
    description: str
    debit: Optional[Decimal] = None
    credit: Optional[Decimal] = None
    balance: Optional[Decimal] = None


class BankStatementSchema(BaseModel):
    document_type: str = "bank_statement"
    bank_name: Optional[str] = None
    account_holder: Optional[str] = None
    account_number_masked: Optional[str] = None
    statement_start_date: date
    statement_end_date: date
    opening_balance: Decimal
    closing_balance: Decimal
    transactions: list[BankTransaction] = Field(default_factory=list)
