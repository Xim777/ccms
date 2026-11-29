"""PDF text extraction with optional local Tesseract OCR fallback."""
from dataclasses import dataclass
from typing import List, Optional

import pymupdf


class PDFExtractionError(ValueError):
    """Raised when bytes have a PDF signature but cannot be opened."""


@dataclass
class PageText:
    page_number: int
    text: str


@dataclass
class ExtractionResult:
    text: str
    page_count: int
    pages_with_text: int
    needs_ocr: bool
    pages: List[PageText]
    ocr_used: bool = False
    ocr_pages: Optional[List[int]] = None
    ocr_error: Optional[str] = None


def _ocr_page(page, language: str = "eng") -> str:
    """OCR a page through PyMuPDF/Tesseract without writing page images to disk."""
    text_page = page.get_textpage_ocr(language=language, dpi=300, full=True)
    return page.get_text("text", textpage=text_page).strip()


def extract_pdf_text(pdf_bytes: bytes, ocr_language: str = "eng") -> ExtractionResult:
    """Extract native text first, then OCR blank or scan-heavy pages.

    If fewer than one-third of pages contain native text, OCR every page.
    OCR failures retain any native text and leave the document reviewable.
    """
    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            native = [page.get_text("text").strip() for page in doc]
            page_count = len(doc)
            native_count = sum(bool(value) for value in native)
            scan_heavy = not any(native) or native_count / max(page_count, 1) < (1 / 3)
            candidates = [
                index for index, value in enumerate(native)
                if scan_heavy or not value
            ]
            extracted = list(native)
            ocr_pages = []
            ocr_error = None

            for index in candidates:
                try:
                    recognized = _ocr_page(doc[index], language=ocr_language)
                except Exception:
                    ocr_error = (
                        "Local OCR could not run. Install the Tesseract executable "
                        "and the requested language data."
                    )
                    break
                if recognized:
                    extracted[index] = recognized
                    ocr_pages.append(index + 1)
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise PDFExtractionError("The uploaded PDF is damaged or cannot be opened.") from exc

    pages = [
        PageText(page_number=index + 1, text=value)
        for index, value in enumerate(extracted)
    ]
    text = "\n\n".join(page.text for page in pages if page.text)
    pages_with_text = sum(bool(page.text) for page in pages)
    needs_ocr = (
        not text
        or pages_with_text / max(page_count, 1) < (1 / 3)
        or (bool(candidates) and not ocr_pages)
    )
    return ExtractionResult(
        text=text,
        page_count=page_count,
        pages_with_text=pages_with_text,
        needs_ocr=needs_ocr,
        pages=pages,
        ocr_used=bool(ocr_pages),
        ocr_pages=ocr_pages,
        ocr_error=ocr_error,
    )
