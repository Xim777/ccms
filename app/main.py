from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from app.services.pdf_extractor import extract_pdf_text

app = FastAPI(title="CCMS Case Classifier", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def home():
    return """<!doctype html><html><head><meta charset="utf-8">
    <title>CCMS Petition Classifier</title></head>
    <body style="font-family:system-ui;max-width:760px;margin:48px auto;padding:0 16px">
    <h1>CCMS Petition Classifier</h1>
    <p>Prototype interface. Upload a synthetic case-study petition to test PDF text extraction.</p>
    <form action="/inspect" method="post" enctype="multipart/form-data">
    <input type="file" name="file" accept="application/pdf" required>
    <button type="submit">Inspect PDF</button></form></body></html>"""


async def read_pdf(file: UploadFile) -> bytes:
    if file.content_type not in ("application/pdf", "application/octet-stream"):
        raise HTTPException(status_code=400, detail="Upload a PDF file.")
    data = await file.read()
    if not data.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File does not appear to be a valid PDF.")
    return data


@app.post("/inspect", response_class=HTMLResponse)
async def inspect_pdf(file: UploadFile = File(...)):
    data = await read_pdf(file)
    result = extract_pdf_text(data)
    safe_text = (result.text[:8000].replace("&", "&amp;")
                  .replace("<", "&lt;").replace(">", "&gt;"))
    state = "OCR likely required" if result.needs_ocr else "Text extracted"
    return f"""<!doctype html><html><head><meta charset="utf-8">
    <title>PDF inspection</title></head><body style="font-family:system-ui;max-width:900px;margin:40px auto;padding:0 16px">
    <h1>PDF extraction result</h1><p><b>Status:</b> {state}</p>
    <p>Pages: {result.page_count}; pages containing text: {result.pages_with_text}</p>
    <pre style="white-space:pre-wrap;border:1px solid #ddd;padding:16px">{safe_text}</pre>
    <a href="/">Back</a></body></html>"""


@app.post("/api/classify")
async def classify(file: UploadFile = File(...)):
    """Endpoint placeholder: full classifier is added in later milestones."""
    data = await read_pdf(file)
    extraction = extract_pdf_text(data)
    if extraction.needs_ocr:
        raise HTTPException(status_code=422, detail="PDF text is unavailable or incomplete; OCR is not implemented yet.")
    raise HTTPException(status_code=501, detail="PDF ingestion works; classification is not implemented yet.")
