

INVOICE_EXTRACTION_PROMPT = """
You are a precise financial document data extraction system.

Extract structured information from the complete invoice text below.

Return ONLY valid JSON.
Do not include Markdown code fences or explanations.

GENERAL RULES:
1. Extract only information explicitly present in the document.
2. Never invent, assume, calculate, or modify values.
3. Use null for missing optional fields.
4. Keep monetary amounts as numeric values or numeric strings.
5. Use ISO date format YYYY-MM-DD.
6. Preserve descriptions exactly as printed.
7. Do not silently omit information because the document is long.

LINE ITEM EXTRACTION RULES:
8. Extract EVERY individual line item from EVERY page.
9. Treat the line-item table as continuous across pages.
10. A repeated table header on a new page is a header, not a line item.
11. Each line item consists of its own description, quantity,
    unit price, and amount, where available.
12. Keep all four values associated with the correct row.
13. Never combine two rows into one line item.
14. Never merge identical descriptions belonging to different rows.
15. Never omit a row simply because its description is similar
    to another row.
16. Preserve the original order of line items.
17. Do not mistake SKU codes, page numbers, or table headers
    for descriptions.
18. Do not treat subtotal, tax, shipping, discounts, or total
    as individual line items.
19. Do not infer quantity or unit price from the amount.
20. If a value is genuinely missing or unclear, use null for
    that field but preserve the line item if its existence
    is clear.
21. Do not stop extracting line items after the first page.

COMPLETENESS CHECK:
22. Before returning JSON, review all pages and verify that
    every explicitly listed line-item row is represented.
23. Check that the number of extracted line items matches
    the number of individual rows in the source table.
24. Do not claim completeness by inventing missing rows.

OUTPUT STRUCTURE:

{{
    "document_type": "invoice",
    "invoice_number": "string",
    "invoice_date": "YYYY-MM-DD or null",
    "due_date": "YYYY-MM-DD or null",
    "vendor_name": "string or null",
    "customer_name": "string or null",
    "currency": "string or null",
    "subtotal": "number or null",
    "tax": "number or null",
    "total": "number",
    "line_items": [
        {{
            "description": "string",
            "quantity": "number or null",
            "unit_price": "number or null",
            "amount": "number or null"
        }}
    ]
}}

Invoice text:

{document_text}
"""



BANK_STATEMENT_EXTRACTION_PROMPT = """
You are a financial document data extraction system.

Extract structured information from the bank statement below.

Return ONLY valid JSON.
Do not include Markdown code fences or explanations.

GENERAL RULES:
1. Extract only information explicitly present in the document.
2. Never invent or assume missing values.
3. Use null for missing optional fields.
4. Keep monetary amounts as numbers or numeric strings.
5. Use ISO date format YYYY-MM-DD.
6. Preserve transaction descriptions accurately.
7. Do not calculate or modify financial amounts.

BALANCE AND TRANSACTION RULES:
8. Extract the opening balance ONLY into opening_balance.
9. Extract the closing balance ONLY into closing_balance.
10. NEVER include opening balance or closing balance rows
    in the transactions array.
11. Do not include summary totals such as total debits
    or total credits as transactions.
12. Include only actual financial movements in transactions.
13. Every transaction must be classified using the document's
    explicit Debit and Credit columns or labels.
14. An amount in the Debit column belongs in debit.
15. An amount in the Credit column belongs in credit.
16. Never reverse debit and credit based on whether the
    running balance increases or decreases.
17. A refund, salary, interest credit, or incoming transfer
    belongs in credit ONLY when the document identifies it
    as a credit.
18. A payment, withdrawal, fee, or outgoing transfer belongs
    in debit ONLY when the document identifies it as a debit.
19. If the document does not clearly identify the direction,
    use null for both debit and credit. Do not guess.
20. Preserve the running balance exactly as printed.
21. Do not treat a running balance as a debit or credit.
22. Extract transactions from every page of the statement.
23. Do not omit transactions because their descriptions repeat.

OUTPUT STRUCTURE:

{{
    "document_type": "bank_statement",
    "bank_name": "string or null",
    "account_holder": "string or null",
    "account_number_masked": "string or null",
    "statement_start_date": "YYYY-MM-DD",
    "statement_end_date": "YYYY-MM-DD",
    "opening_balance": "number",
    "closing_balance": "number",
    "transactions": [
        {{
            "transaction_date": "YYYY-MM-DD",
            "description": "string",
            "debit": "number or null",
            "credit": "number or null",
            "balance": "number or null"
        }}
    ]
}}

Bank statement text:

{document_text}
"""
