import os

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import HTMLResponse
from app.services.pdf_extractor import PDFExtractionError, extract_pdf_text
from app.services.respondent_extractor import extract_respondent_evidence
from app.services.party_classifier import PartyModelUnavailable, predict_party
from app.services.department_classifier import DepartmentModelUnavailable, predict_department
from app.services.review_policy import decide_review
from app.services.hybrid_pipeline import classify_hybrid
from app.services.retrieval import RetrievalUnavailable

app = FastAPI(title="CCMS Case Classifier", version="0.5.0")

MAX_UPLOAD_BYTES = 20 * 1024 * 1024


def classifier_mode() -> str:
    """'lr' (default, the original pipeline) or 'hybrid' (retrieval + LLM).

    The default stays 'lr' so a deployment changes behaviour only when
    CCMS_CLASSIFIER=hybrid is set explicitly.
    """
    return os.getenv("CCMS_CLASSIFIER", "lr").strip().lower()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def home():
    page = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>CCMS Petition Classifier</title>
  <style>
    :root { color-scheme: light; font-family: system-ui, -apple-system, sans-serif; color: #172033; background: #f4f6fa; }
    body { max-width: 820px; margin: 40px auto; padding: 0 18px 48px; }
    header, section { background: white; border: 1px solid #dce2ec; border-radius: 12px; padding: 24px; margin-bottom: 18px; }
    h1 { margin: 0 0 8px; font-size: 1.8rem; }
    h2 { margin-top: 0; font-size: 1.2rem; }
    p { line-height: 1.55; }
    .muted { color: #596579; font-size: .94rem; }
    label { display: block; font-weight: 650; margin: 18px 0 8px; }
    input[type=file] { width: 100%; padding: 12px; border: 1px solid #cbd3df; border-radius: 8px; background: #fff; box-sizing: border-box; }
    button { margin-top: 16px; border: 0; border-radius: 8px; padding: 12px 18px; font: inherit; font-weight: 650; background: #173e77; color: white; cursor: pointer; }
    button:disabled { opacity: .55; cursor: wait; }
    #status, #review { padding: 12px 14px; border-radius: 8px; margin: 14px 0; }
    #status { background: #eef2f8; }
    #review { background: #fff2d8; border: 1px solid #e7c36a; }
    [hidden] { display: none !important; }
    dl { display: grid; grid-template-columns: minmax(130px, 190px) 1fr; gap: 12px; }
    dt { font-weight: 650; } dd { margin: 0; overflow-wrap: anywhere; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f6f8fb; padding: 14px; border-radius: 8px; }
    .api { overflow-wrap: anywhere; }
    .evidence-list { display: grid; gap: 12px; }
    .evidence-item { border: 1px solid #dce2ec; border-left: 4px solid #496b9c; border-radius: 8px; padding: 12px 14px; background: #fbfcfe; }
    .evidence-page { font-weight: 700; margin: 0 0 7px; color: #243c5e; }
    .evidence-text { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5; }
    @media (max-width: 560px) { body { margin-top: 18px; } dl { grid-template-columns: 1fr; gap: 5px; } dd { margin-bottom: 12px; } }
  </style>
</head>
<body>
  <header>
    <h1>CCMS Petition Classifier</h1>
    <p>Upload a synthetic case-study petition PDF to get a preliminary party classification and, for State cases, a department suggestion.</p>
    <p class="muted">Prototype only. The output is decision support, not a legal determination. An officer must verify the petition and routing.</p>
  </header>
  <section>
    <h2>Classify a petition</h2>
    <form id="classify-form">
      <label for="petition">Petition PDF (maximum 20 MB)</label>
      <input id="petition" name="file" type="file" accept=".pdf,application/pdf" required>
      <button id="submit-button" type="submit">Classify PDF</button>
    </form>
    <p id="status" role="status" aria-live="polite" hidden></p>
    <div id="results" hidden>
      <div id="review" role="alert" hidden><strong>Human review required.</strong> Check the original petition before taking action.</div>
      <h2>Classification result</h2>
      <dl>
        <dt>Party</dt><dd id="party"></dd>
        <dt>Department</dt><dd id="department"></dd>
        <dt>Confidence score</dt><dd id="confidence"></dd>
        <dt>Review flag</dt><dd id="review-flag"></dd>
      </dl>
      <h3>Evidence</h3>
      <div id="evidence" class="evidence-list" aria-live="polite"></div>
      <h3>Reason / review notes</h3>
      <p id="reason"></p>
      <p class="muted">Confidence is a model score, not a calibrated probability. The evidence excerpt is a heuristic respondent-section extraction; the model uses the petition text.</p>
    </div>
  </section>
  <section>
    <h2>API</h2>
    <p class="api">POST <code>/api/classify</code> — multipart form field <code>file</code>. Interactive API documentation: <a href="/docs">/docs</a>.</p>
  </section>
<script>
(() => {
  const form = document.getElementById('classify-form');
  const fileInput = document.getElementById('petition');
  const button = document.getElementById('submit-button');
  const status = document.getElementById('status');
  const results = document.getElementById('results');
  const review = document.getElementById('review');
  const setText = (id, value) => { document.getElementById(id).textContent = value; };
  const renderEvidence = (raw) => {
    const container = document.getElementById('evidence');
    container.replaceChildren();
    const chunks = String(raw || '').split(String.fromCharCode(10) + 'Page ');
    const entries = chunks.map((chunk, index) => {
      const value = index === 0 ? chunk : 'Page ' + chunk;
      const separator = value.indexOf(':');
      if (separator > 0 && value.slice(0, separator).startsWith('Page ')) {
        const page = value.slice(5, separator).trim();
        if (/^[0-9]+$/.test(page)) return { page, text: value.slice(separator + 1).trim() };
      }
      return { page: null, text: value.trim() };
    }).filter((entry) => entry.text.trim());
    if (!entries.length) entries.push({ page: null, text: 'No respondent evidence was returned.' });
    entries.forEach((entry) => {
      const card = document.createElement('article');
      card.className = 'evidence-item';
      if (entry.page) {
        const heading = document.createElement('p');
        heading.className = 'evidence-page';
        heading.textContent = 'Page ' + entry.page + ' — Respondent evidence';
        card.appendChild(heading);
      }
      const paragraph = document.createElement('p');
      paragraph.className = 'evidence-text';
      paragraph.textContent = entry.text;
      card.appendChild(paragraph);
      container.appendChild(card);
    });
  };

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    results.hidden = true;
    review.hidden = true;
    const file = fileInput.files && fileInput.files[0];
    if (!file) {
      status.textContent = 'Choose a PDF file first.';
      status.hidden = false;
      return;
    }
    if (file.size > 20 * 1024 * 1024) {
      status.textContent = 'This file exceeds the 20 MB limit. Choose a smaller PDF.';
      status.hidden = false;
      return;
    }
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      status.textContent = 'Select a file with a .pdf extension.';
      status.hidden = false;
      return;
    }

    button.disabled = true;
    button.textContent = 'Classifying…';
    status.textContent = 'Uploading PDF and running the classifiers. Please wait.';
    status.hidden = false;
    try {
      const body = new FormData();
      body.append('file', file);
      const response = await fetch('/api/classify', { method: 'POST', body });
      const payload = await response.json().catch(() => ({}));
      if (!response.ok) {
        const detail = typeof payload.detail === 'string' ? payload.detail : 'The server could not classify this PDF.';
        const messages = {
          400: 'Upload rejected: ' + detail,
          413: 'File too large: ' + detail,
          422: 'PDF needs attention: ' + detail,
          503: 'Classifier unavailable: ' + detail
        };
        throw new Error(messages[response.status] || detail);
      }
      setText('party', payload.party || 'Not returned');
      setText('department', payload.department || 'Not applicable / not assigned');
      const score = Number(payload.confidence);
      setText('confidence', Number.isFinite(score) ? score.toFixed(3) + ' (' + (score * 100).toFixed(1) + '% model score)' : 'Unavailable');
      setText('review-flag', payload.needs_review ? 'Yes' : 'No');
      renderEvidence(payload.evidence || 'No evidence text returned.');
      setText('reason', payload.reason || 'No additional reason provided.');
      review.hidden = !payload.needs_review;
      results.hidden = false;
      status.textContent = 'Classification completed.';
    } catch (error) {
      status.textContent = error instanceof Error ? error.message : 'Request failed. Check the connection and try again.';
    } finally {
      button.disabled = false;
      button.textContent = 'Classify PDF';
    }
  });
})();
</script>
</body>
</html>"""
    if classifier_mode() == "hybrid":
        page = page.replace("% model score)", "% of independent votes agree)").replace(
            "Confidence is a model score, not a calibrated probability. The evidence excerpt is a heuristic respondent-section extraction; the model uses the petition text.",
            "Confidence is the share of independent votes (repeated LLM runs, similar labelled petitions, the logistic regression model) that agree with the result. It is not a calibrated probability. The review flag is set whenever these sources disagree or the LLM's evidence cannot be found in the petition.",
        )
    return page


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
        "ocr_used": result.ocr_used,
        "ocr_pages": result.ocr_pages or [],
        "ocr_error": result.ocr_error,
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
    state = ("OCR completed" if result.ocr_used else "OCR could not run" if result.ocr_error else "OCR likely required" if result.needs_ocr else "Native text extracted")
    evidence_html = "".join(
        f"<li>Page {item.page}: {item.text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')}</li>"
        for item in evidence
    ) or "<li>No respondent-section evidence found by the first-pass heuristic.</li>"
    return f"""<!doctype html><html><head><meta charset="utf-8">
    <title>PDF inspection</title></head><body style="font-family:system-ui;max-width:900px;margin:40px auto;padding:0 16px">
    <h1>PDF extraction result</h1><p><b>Status:</b> {state}</p>
    <p>Pages: {result.page_count}; pages containing text: {result.pages_with_text}</p>
    <p>OCR pages: {", ".join(map(str, result.ocr_pages or [])) or "None"}</p>
    <h2>Respondent evidence (heuristic)</h2><ul>{evidence_html}</ul>
    <h2>Extracted text</h2><pre style="white-space:pre-wrap;border:1px solid #ddd;padding:16px">{safe_text}</pre>
    <a href="/">Back</a></body></html>"""


@app.post("/api/classify")
async def classify(file: UploadFile = File(...)):
    """Classify party and, for State cases, route to a canonical department."""
    data = await read_pdf(file)
    extraction, evidence_items = inspect_bytes(data)
    if extraction.needs_ocr:
        detail = extraction.ocr_error or "OCR was attempted but did not recover enough text. Please review the PDF manually."
        raise HTTPException(status_code=422, detail=detail)

    evidence_text = "\n".join(
        f"Page {item.page}: {item.text}" for item in evidence_items
    )

    if classifier_mode() == "hybrid":
        try:
            outcome = await run_in_threadpool(classify_hybrid, extraction.text, evidence_items)
        except RetrievalUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except PartyModelUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except DepartmentModelUnavailable as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        decision = outcome.decision
        evidence_parts = []
        if decision.evidence_quote:
            evidence_parts.append(f"LLM-cited evidence: {decision.evidence_quote}")
        if evidence_text:
            evidence_parts.append(evidence_text)
        reason = decision.reason
        if extraction.ocr_used:
            reason = f"{reason} OCR was used; verify the extracted text against the original PDF."
        return {
            "party": decision.party,
            "department": decision.department,
            "confidence": decision.confidence,
            "needs_review": decision.needs_review or extraction.ocr_used,
            "evidence": "\n".join(evidence_parts) or "No respondent evidence was located.",
            "reason": reason,
        }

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

    evidence = evidence_text or "No respondent-section evidence was detected by the respondent-section heuristic; classification used extracted petition text."
    review = decide_review(
        party_confidence=prediction["confidence"],
        department_confidence=department_confidence,
        is_state=prediction["party"] == "State",
        respondent_evidence_found=bool(evidence_items),
    )

    review_reason = review.reason
    if extraction.ocr_used:
        review_reason = f"{review_reason} OCR was used; verify the extracted text against the original PDF."
    return {
        "party": prediction["party"],
        "department": department,
        "confidence": confidence,
        "needs_review": review.needs_review or extraction.ocr_used,
        "evidence": evidence,
        "reason": review_reason,
    }
