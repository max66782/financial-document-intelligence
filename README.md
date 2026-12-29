
# Financial Document Intelligence & Validation Engine

An AI-powered financial document processing system that extracts structured information from invoices and bank statements, validates it using deterministic business rules, and routes exceptions to a human review queue.

The system combines local LLM-based extraction with rule-based validation to make financial document processing more reliable and auditable.

## Problem Statement

Financial documents such as invoices and bank statements contain important information in semi-structured PDF formats.

Manually extracting and verifying this information is time-consuming and error-prone.

This project automates the process while maintaining a clear separation between AI-based extraction and deterministic financial validation.

## Key Features

- PDF upload and text extraction using PyMuPDF.
- Invoice and bank statement classification.
- Structured extraction using a locally hosted Qwen2.5 3B model through Ollama.
- Pydantic-based schema validation.
- Deterministic invoice total and bank balance reconciliation.
- PostgreSQL persistence.
- Human-in-the-loop review queue for documents requiring attention.
- REST API built with FastAPI.
- Evaluation framework with labelled ground-truth datasets.
- Docker and Docker Compose deployment.

## System Architecture

```text
                 PDF Upload
                     |
                     v
              FastAPI Endpoint
                     |
                     v
              PDF Text Extraction
                  (PyMuPDF)
                     |
                     v
             Document Classification
                /           \
               /             \
          Invoice         Bank Statement
              \               /
               \             /
                     v
             Local LLM Extraction
                (Ollama)
                     |
                     v
             Pydantic Validation
                     |
                     v
          Deterministic Business Rules
              /             \
             /               \
       Validation Pass    Validation Failure
             |                   |
             v                   v
       PostgreSQL          Human Review Queue
             |
             v
         API Response
```

**Core design principle:** The LLM extracts information; deterministic Python code validates it; humans resolve exceptions.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.11 |
| API | FastAPI |
| PDF Processing | PyMuPDF |
| Local LLM | Ollama, Qwen2.5 3B |
| Data Validation | Pydantic |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Testing | Pytest |
| Containerization | Docker, Docker Compose |

## Extracted Information

### Invoices

- Invoice number and dates
- Vendor and customer details
- Currency
- Subtotal, tax and total
- Line-item descriptions
- Quantity, unit price and amount

### Bank Statements

- Bank and account holder
- Masked account number
- Statement period
- Opening and closing balances
- Transaction dates and descriptions
- Debit, credit and running balances

## Deterministic Validation

The system does not rely on an LLM to decide whether financial calculations are correct.

**Invoice validation**

Checks whether:

- Subtotal + tax = total
- Quantity × unit price = line-item amount
- Sum of line-item amounts = subtotal

**Bank statement validation**

Checks whether:

- Opening balance + total credits − total debits = closing balance

A tolerance of 0.01 is used for applicable monetary comparisons.

Documents that fail validation are routed for human review rather than silently accepted.

## Evaluation Results

### Synthetic Evaluation

| Metric | Result |
|---|---:|
| Documents evaluated | 23 |
| Fields evaluated | 385 |
| Field-level accuracy | 100% |
| Schema validity | 100% |
| Exact match | 100% |
| Decision accuracy | 100% |
| Review rate | 21.74% |
| False acceptance rate | 0% |

The synthetic evaluation contains controlled invoice and bank statement documents, including deliberately inconsistent financial records.

### External Specimen Evaluation

| Document Type | Documents | Correct Fields |
|---|---:|---:|
| Invoices | 3 | 262 / 262 |
| Bank Statements | 1 | 167 / 167 |

These external specimens are limited in number and are not representative of all commercial document formats.

**Important:** The reported results demonstrate performance on the evaluated datasets, not guaranteed real-world accuracy.

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/documents/upload` | Upload and process a PDF |
| GET | `/documents` | List processed documents |
| GET | `/documents/{document_id}` | Retrieve document details |
| GET | `/reviews/pending` | Retrieve pending reviews |
| POST | `/reviews/{review_id}/resolve` | Approve or reject a review |

Interactive API documentation is available at:

`http://localhost:8000/docs`

## Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/max66782/financial-document-intelligence.git
cd financial-document-intelligence
```

### 2. Create and activate a virtual environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start PostgreSQL

Create a PostgreSQL database named:

`financial_docs_db`

Configure `DATABASE_URL` if your local PostgreSQL credentials or database settings differ from the defaults in `src/database/session.py`.

### 5. Start Ollama

Install Ollama and pull the required model:

```bash
ollama pull qwen2.5:3b
```

Ensure the Ollama service is running locally.

### 6. Initialize the database

```bash
python -m src.database.init_db
```

### 7. Start the API

```bash
uvicorn app.main:app --reload
```

## Running with Docker

Prerequisites:

- Docker Desktop
- Ollama installed and running on the host machine
- Qwen2.5 3B model pulled locally

Start Ollama and ensure the model is available:

```bash
ollama list
```

Build and start the application:

```bash
docker compose build
docker compose up -d
```

Docker Compose starts:

- FastAPI application
- PostgreSQL database
- Persistent database and uploaded-document volumes

The API container connects to the host Ollama service through `host.docker.internal`.

Check running containers:

```bash
docker compose ps
```

Check API health:

```bash
curl http://localhost:8000/health
```

View API logs:

```bash
docker compose logs api
```

Stop services:

```bash
docker compose down
```

The named volumes are preserved when using `docker compose down`.

**Note:** The default database credentials in `docker-compose.yml` are development credentials. Replace them with securely managed secrets before production deployment.

## Running Tests

Activate the virtual environment and execute:

```bash
pytest -q
```

Latest verified test result:

**58 passed.**

## Project Structure

```text
financial-document-intelligence/
│
├── app/
│   ├── api/
│   └── schemas/
│
├── src/
│   ├── database/
│   ├── evaluation/
│   ├── extraction/
│   ├── llm/
│   ├── services/
│   └── validation/
│
├── tests/
│   ├── fixtures/
│   └── unit/
│
├── scripts/
├── data/
│   └── evaluation/
│
├── reports/
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── requirements.txt
└── README.md
```

## Current Scope and Limitations

- Supports text-based PDF documents.
- Scanned documents requiring OCR are outside the current scope.
- Document layouts outside supported deterministic extraction patterns may require human review.
- Evaluation datasets are limited and do not establish production-grade generalization.
- Ollama currently runs locally or on the host machine rather than inside the application container.
- Human review is exposed through API endpoints; a dedicated frontend is outside the current scope.

## Future Improvements

- OCR support for scanned financial documents.
- Broader evaluation across diverse real-world document layouts.
- Improved observability and structured logging.
- Authentication and role-based access control.
- Production secret management and deployment.

## Author

**Krishn Bhushan Singh**

B.Tech, Electrical Engineering — IIT Roorkee(2024)

GitHub: https://github.com/max66782

---

*Built as a practical Applied AI and FinTech engineering project, focusing on structured extraction, deterministic validation, evaluation, and human oversight.*
