import pytest
import pymupdf
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def make_pdf(text="Petition text"):
    doc = pymupdf.open()
    page = doc.new_page()
    if text:
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_api_inspect_returns_extraction_and_evidence():
    response = client.post(
        "/api/inspect",
        files={"file": ("petition.pdf", make_pdf("Respondents:\nState of Tamil Nadu"), "application/pdf")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["page_count"] == 1
    assert body["needs_ocr"] is False
    assert body["respondent_evidence"]
    assert body["respondent_evidence"][0]["page"] == 1


def test_upload_rejects_non_pdf_signature():
    response = client.post(
        "/api/inspect",
        files={"file": ("notes.pdf", b"not a pdf", "application/pdf")},
    )
    assert response.status_code == 400


def test_upload_rejects_wrong_content_type():
    response = client.post(
        "/api/inspect",
        files={"file": ("notes.txt", b"%PDF-1.4", "text/plain")},
    )
    assert response.status_code == 400


def test_classify_still_marks_scanned_document_for_ocr():
    response = client.post(
        "/api/classify",
        files={"file": ("scanned.pdf", make_pdf(""), "application/pdf")},
    )
    assert response.status_code == 422



def test_classify_returns_state_party_and_department_prediction(monkeypatch):
    from app import main

    monkeypatch.setattr(main, "predict_party", lambda text: {"party": "State", "confidence": 0.91})
    monkeypatch.setattr(main, "predict_department", lambda text: {"department": "Finance", "confidence": 0.82})
    response = client.post(
        "/api/classify",
        files={
            "file": (
                "petition.pdf",
                make_pdf("Respondents:\nState of Tamil Nadu"),
                "application/pdf",
            )
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["party"] == "State"
    assert body["department"] == "Finance"
    assert body["confidence"] == 0.82
    assert body["needs_review"] is True
    assert "Page 1:" in body["evidence"]


@pytest.mark.parametrize("party", ["Central", "Private"])
def test_classify_does_not_predict_department_for_non_state(monkeypatch, party):
    from app import main

    monkeypatch.setattr(main, "predict_party", lambda text: {"party": party, "confidence": 0.93})
    def department_must_not_run(text):
        raise AssertionError("Department model must only run for State cases")
    monkeypatch.setattr(main, "predict_department", department_must_not_run)
    response = client.post(
        "/api/classify",
        files={"file": ("petition.pdf", make_pdf("Respondents: Union of India"), "application/pdf")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["party"] == party
    assert body["department"] is None
    assert body["confidence"] == 0.93
    assert body["needs_review"] is True
