import pymupdf
from app.services.pdf_extractor import extract_pdf_text


def create_pdf(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    result = doc.tobytes()
    doc.close()
    return result


def test_extract_text_from_pdf():
    result = extract_pdf_text(create_pdf("Respondent: State of Tamil Nadu"))
    assert "State of Tamil Nadu" in result.text
    assert result.page_count == 1
    assert result.pages_with_text == 1
    assert result.needs_ocr is False
