"""Local PDF text extraction; uploaded documents stay in this process."""
from dataclasses import dataclass
from typing import List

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


def extract_pdf_text(pdf_bytes: bytes) -> ExtractionResult:
    """Extract text page-by-page and preserve page numbers for evidence citations."""
    try:
        with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
            pages = [
                PageText(page_number=index + 1, text=page.get_text("text").strip())
                for index, page in enumerate(doc)
            ]
    except (pymupdf.FileDataError, RuntimeError, ValueError) as exc:
        raise PDFExtractionError("The uploaded PDF is damaged or cannot be opened.") from exc

    text = "\n\n".join(page.text for page in pages if page.text)
    page_count = len(pages)
    pages_with_text = sum(bool(page.text) for page in pages)

    # A document with text on fewer than one-third of pages is likely scanned,
    # mixed, or otherwise unsuitable for reliable text-only processing.
    needs_ocr = not text or pages_with_text / max(page_count, 1) < (1 / 3)

    return ExtractionResult(
        text=text,
        page_count=page_count,
        pages_with_text=pages_with_text,
        needs_ocr=needs_ocr,
        pages=pages,
    )
