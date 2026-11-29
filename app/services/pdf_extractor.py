"""Local PDF text extraction; no document leaves this process."""
from dataclasses import dataclass
import pymupdf


@dataclass
class ExtractionResult:
    text: str
    page_count: int
    pages_with_text: int
    needs_ocr: bool


def extract_pdf_text(pdf_bytes: bytes) -> ExtractionResult:
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        page_texts = [page.get_text("text").strip() for page in doc]
    text = "\\n\\n".join(part for part in page_texts if part)
    count = len(page_texts)
    pages_with_text = sum(bool(part) for part in page_texts)
    return ExtractionResult(
        text=text,
        page_count=count,
        pages_with_text=pages_with_text,
        needs_ocr=(not text or pages_with_text < max(1, count // 3)),
    )
