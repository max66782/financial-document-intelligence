
from fastapi.testclient import TestClient

from app.main import app
import app.main as main_module
from pathlib import Path

from datetime import datetime, timezone
from types import SimpleNamespace

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "service": "financial-document-intelligence",
    }


def test_upload_rejects_non_pdf_file():
    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.txt",
                b"This is not a PDF",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only PDF files are supported."


def test_upload_rejects_invalid_pdf_content():
    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "invalid.pdf",
                b"This is not a valid PDF",
                "application/pdf",
            )
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Uploaded file is not a valid PDF."



def test_upload_accepts_valid_pdf(tmp_path, monkeypatch):
    monkeypatch.setattr(main_module, "RAW_DATA_DIR", tmp_path)

    def mock_process_document(file_path):
        assert file_path.endswith(".pdf")
        assert Path(file_path).exists()

        return {
            "document_id": 101,
            "file_name": Path(file_path).name,
            "document_type": "invoice",
            "status": "passed",
        }

    monkeypatch.setattr(
        main_module,
        "process_document",
        mock_process_document,
    )

    pdf_content = b"%PDF-1.4\nMock PDF content"

    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.pdf",
                pdf_content,
                "application/pdf",
            )
        },
    )

    assert response.status_code == 200
    assert response.json()["document_id"] == 101
    assert response.json()["status"] == "passed"

    # The uploaded PDF should remain stored after successful processing.
    stored_files = list(tmp_path.glob("*.pdf"))
    assert len(stored_files) == 1


def test_retrieve_document(monkeypatch):
    fake_document = SimpleNamespace(
        id=101,
        file_name="sample.pdf",
        document_type="invoice",
        status="passed",
        extracted_data={"invoice_number": "INV-001"},
        validation_errors=[],
        created_at=datetime(2026, 12, 28, tzinfo=timezone.utc),
    )

    class FakeSession:
        def close(self):
            pass

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "get_document",
        lambda db, document_id: (
            fake_document if document_id == 101 else None
        ),
    )

    response = client.get("/documents/101")

    assert response.status_code == 200
    assert response.json()["document_id"] == 101
    assert response.json()["extracted_data"]["invoice_number"] == "INV-001"


def test_list_documents(monkeypatch):
    fake_documents = [
        SimpleNamespace(
            id=101,
            file_name="sample_invoice.pdf",
            document_type="invoice",
            status="passed",
            created_at=datetime(2026, 12, 28, tzinfo=timezone.utc),
        ),
        SimpleNamespace(
            id=102,
            file_name="sample_statement.pdf",
            document_type="bank_statement",
            status="review_required",
            created_at=datetime(2026, 12, 28, tzinfo=timezone.utc),
        ),
    ]

    class FakeSession:
        def close(self):
            pass

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "get_documents",
        lambda db, limit, offset: fake_documents,
    )

    response = client.get("/documents?limit=10&offset=0")

    assert response.status_code == 200
    assert response.json()["count"] == 2
    assert len(response.json()["documents"]) == 2


def test_list_pending_reviews(monkeypatch):
    fake_reviews = [
        SimpleNamespace(
            id=1,
            document_id=101,
            document=SimpleNamespace(
                file_name="invalid_invoice.pdf",
                document_type="invoice",
            ),
            status="pending",
            review_reason=["Invoice total mismatch"],
            created_at=datetime(2026, 12, 28, tzinfo=timezone.utc),
        )
    ]

    class FakeSession:
        def close(self):
            pass

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "get_pending_reviews",
        lambda db: fake_reviews,
    )

    response = client.get("/reviews/pending")

    assert response.status_code == 200
    assert response.json()["count"] == 1
    assert response.json()["reviews"][0]["review_status"] == "pending"
    assert response.json()["reviews"][0]["review_reason"] == [
        "Invoice total mismatch"
    ]



def test_resolve_review(monkeypatch):
    fake_review = SimpleNamespace(
        id=1,
        document_id=101,
        status="approved",
        reviewer_notes="Verified manually.",
        reviewed_at=datetime(2026, 12, 28, tzinfo=timezone.utc),
    )

    class FakeSession:
        def close(self):
            pass

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "resolve_review",
        lambda db, review_id, decision, reviewer_notes=None: fake_review,
    )

    response = client.post(
        "/reviews/1/resolve",
        json={
            "decision": "approved",
            "reviewer_notes": "Verified manually.",
        },
    )
    print("API RESPONSE:", response.json())

    assert response.status_code == 200
    assert response.json()["review_id"] == 1
    assert response.json()["document_id"] == 101
    assert response.json()["review_status"] == "approved"
    assert response.json()["reviewer_notes"] == "Verified manually."


def test_resolve_review_rejects_invalid_decision():
    response = client.post(
        "/reviews/1/resolve",
        json={
            "decision": "maybe",
            "reviewer_notes": "Invalid decision test.",
        },
    )

    assert response.status_code == 422


def test_resolve_review_not_found(monkeypatch):
    class FakeSession:
        def close(self):
            pass

    def fake_resolve_review(db, review_id, decision, reviewer_notes=None):
        raise ValueError(f"Review not found: {review_id}")

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "resolve_review",
        fake_resolve_review,
    )

    response = client.post(
        "/reviews/999/resolve",
        json={
            "decision": "approved",
            "reviewer_notes": "Testing missing review.",
        },
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_resolve_already_resolved_review(monkeypatch):
    class FakeSession:
        def close(self):
            pass

    def fake_resolve_review(db, review_id, decision, reviewer_notes=None):
        raise ValueError(f"Review already resolved: {review_id}")

    monkeypatch.setattr(main_module, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        main_module,
        "resolve_review",
        fake_resolve_review,
    )

    response = client.post(
        "/reviews/1/resolve",
        json={
            "decision": "rejected",
            "reviewer_notes": "Attempting a second resolution.",
        },
    )

    assert response.status_code == 409
    assert "already resolved" in response.json()["detail"].lower()
