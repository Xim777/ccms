from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home_page_exposes_pdf_classification_workflow():
    response = client.get("/")
    assert response.status_code == 200
    assert "CCMS Petition Classifier" in response.text
    assert 'id="classify-form"' in response.text
    assert 'name="file"' in response.text
    assert "Classify PDF" in response.text
    for field in ("party", "department", "confidence", "review-flag", "evidence", "reason"):
        assert f'id="{field}"' in response.text
    assert "/api/classify" in response.text
    assert "human" in response.text.lower()
    assert "calibrated probability" in response.text

    assert "card.className = 'evidence-item'" in response.text
    assert "heading.className = 'evidence-page'" in response.text
    assert "Respondent evidence" in response.text
    assert "String.fromCharCode(10) + 'Page '" in response.text
    assert "paragraph.textContent = entry.text" in response.text
