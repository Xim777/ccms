import pymupdf
import pytest

from app.services.pdf_extractor import PDFExtractionError, extract_pdf_text
from app.services.respondent_extractor import extract_respondent_evidence


def create_pdf(*page_texts: str) -> bytes:
    doc = pymupdf.open()
    for text in page_texts:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    result = doc.tobytes()
    doc.close()
    return result


def test_extract_text_and_page_metadata():
    result = extract_pdf_text(create_pdf("Petition text", "Respondent: State of Tamil Nadu"))
    assert "Petition text\n\nRespondent" in result.text
    assert result.page_count == 2
    assert result.pages_with_text == 2
    assert result.needs_ocr is False
    assert [page.page_number for page in result.pages] == [1, 2]


def test_blank_pdf_is_flagged_for_ocr():
    result = extract_pdf_text(create_pdf("", ""))
    assert result.page_count == 2
    assert result.pages_with_text == 0
    assert result.needs_ocr is True


def test_low_text_ratio_is_flagged_for_ocr():
    result = extract_pdf_text(create_pdf("Readable page", "", "", ""))
    assert result.pages_with_text == 1
    assert result.needs_ocr is True


def test_invalid_pdf_bytes_raise_domain_error():
    with pytest.raises(PDFExtractionError):
        extract_pdf_text(b"%PDF-not-a-valid-document")


def test_respondent_heading_produces_page_cited_evidence():
    result = extract_pdf_text(create_pdf(
        "IN THE HIGH COURT\nPetition details",
        "RESPONDENTS:\n1. State of Tamil Nadu\n2. The District Collector, Chennai\nPrayer follows",
    ))
    evidence = extract_respondent_evidence(result.pages)
    assert evidence
    assert evidence[0].page == 2
    assert "State of Tamil Nadu" in evidence[0].text
    assert evidence[0].kind == "respondent_section"


def test_respondent_mention_is_captured_when_heading_is_absent():
    result = extract_pdf_text(create_pdf("The respondent shall file a counter affidavit."))
    evidence = extract_respondent_evidence(result.pages)
    assert len(evidence) == 1
    assert evidence[0].kind == "respondent_mention"
