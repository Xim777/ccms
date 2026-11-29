from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from app.services.pdf_extractor import PDFExtractionError, extract_pdf_text
from app.services.respondent_extractor import extract_respondent_evidence
from app.services.party_classifier import PartyModelUnavailable, predict_party
from app.services.department_classifier import DepartmentModelUnavailable, predict_department
from app.services.review_policy import decide_review

app = FastAPI(title="CCMS Case Classifier", version="0.3.0")

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html><html><head><meta charset="utf-8">
    <title>CCMS Petition Classifier</title></head>
    <body style="font-family:system-ui;max-width:760px;margin:48px auto;padding:0 16px">
    <h1>CCMS Petition Classifier</h1>
    <p>Prototype interface. Upload a synthetic case-study petition to inspect local PDF text extraction.</p>
    <form action="/inspect" method="post" enctype="multipart/form-data">
    <input type="file" name="file" accept="application/pdf" required>
    <button type="submit">Inspect PDF</button></form></body></html>"""


async def read_pdf(file: UploadFile) -> bytes:
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF file.")

    # Read at most one byte beyond the limit so oversized uploads are rejected
    # without buffering the entire file into memory.
    data = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds the 20 MB upload limit.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="File does not appear to be a valid PDF.")
    return data


def inspect_bytes(data: bytes):
    try:
        result = extract_pdf_text(data)
    except PDFExtractionError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    evidence = extract_respondent_evidence(result.pages)
    return result, evidence


@app.post("/api/inspect")
async def inspect_api(file: UploadFile = File(...)):
    """Return extraction diagnostics and page-cited respondent evidence."""
    data = await read_pdf(file)
    result, evidence = inspect_bytes(data)
    return {
        "page_count": result.page_count,
        "pages_with_text": result.pages_with_text,
        "needs_ocr": result.needs_ocr,
        "text": result.text,
        "respondent_evidence": [
            {"page": item.page, "text": item.text, "kind": item.kind}
            for item in evidence
        ],
    }


@app.post("/inspect", response_class=HTMLResponse)
async def inspect_pdf(file: UploadFile = File(...)):
    data = await read_pdf(file)
    result, evidence = inspect_bytes(data)
    safe_text = (result.text[:8000].replace("&", "&amp;")
                  .replace("<", "&lt;").replace(">", "&gt;"))
    state = "OCR likely required" if result.needs_ocr else "Text extracted"
    evidence_html = "".join(
        f"<li>Page {item.page}: {item.text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}</li>"
        for item in evidence
    ) or "<li>No respondent-section evidence found by the first-pass heuristic.</li>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
    <title>PDF inspection</title></head><body style="font-family:system-ui;max-width:900px;margin:40px auto;padding:0 16px">
    <h1>PDF extraction result</h1><p><b>Status:</b> {state}</p>
    <p>Pages: {result.page_count}; pages containing text: {result.pages_with_text}</p>
    <h2>Respondent evidence (heuristic)</h2><ul>{evidence_html}</ul>
    <h2>Extracted text</h2><pre style="white-space:pre-wrap;border:1px solid #ddd;padding:16px">{safe_text}</pre>
    <a href="/">Back</a></body></html>"""


@app.post("/api/classify")
async def classify(file: UploadFile = File(...)):
    """Classify party and, for State cases, route to a canonical department."""
    data = await read_pdf(file)
    extraction, evidence_items = inspect_bytes(data)
    if extraction.needs_ocr:
        raise HTTPException(status_code=422, detail="PDF text is unavailable or incomplete; OCR is not implemented yet.")

    try:
        prediction = predict_party(extraction.text)
    except PartyModelUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    department = None
    department_confidence = None
    confidence = prediction["confidence"]
    if prediction["party"] == "State":
        try:
            department_prediction = predict_department(extraction.text)
        except DepartmentModelUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        department = department_prediction["department"]
        department_confidence = department_prediction["confidence"]
        confidence = min(confidence, department_confidence)

    evidence = " ".join(
        f"Page {item.page}: {item.text}" for item in evidence_items
    ) or "No respondent-section evidence was detected by the respondent-section heuristic; classification used extracted petition text."
    review = decide_review(
        party_confidence=prediction["confidence"],
        department_confidence=department_confidence,
        is_state=prediction["party"] == "State",
        respondent_evidence_found=bool(evidence_items),
    )

    return {
        "party": prediction["party"],
        "department": department,
        "confidence": confidence,
        "needs_review": review.needs_review,
        "evidence": evidence,
        "reason": review.reason,
    }
