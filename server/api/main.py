"""UnderDrafter API — the stateless HTTP skin.

Nothing here touches disk: uploads are processed in memory and results are
returned in the response. Request bodies are never logged (uvicorn access
logs are fine; payloads never). Maps + account data (future) are the only
server-side state.

pipeline/ never imports this package; the dependency arrow is one-way.
"""
import io
import json
import os
import time

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from pipeline import detect as detect_mod
from pipeline import fill as fill_mod
from pipeline import inject as inject_mod
from pipeline import integrity

MAX_BYTES = 25 * 1024 * 1024  # 25MB upload ceiling

app = FastAPI(title="UnderDrafter", version="0.1.0")
_origins = os.environ.get("CORS_ORIGINS", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Fill-Receipt", "X-Content-Hash", "X-Injected"],
)


async def _read_pdf(upload: UploadFile) -> io.BytesIO:
    raw = await upload.read()
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, f"file exceeds {MAX_BYTES // (1024*1024)}MB limit")
    if not raw.startswith(b"%PDF"):
        raise HTTPException(415, "not a PDF")
    return io.BytesIO(raw)


@app.get("/health")
def health():
    return {"api": "ok", "stateless": True}


@app.post("/detect")
async def detect_blanks(form: UploadFile = File(...)):
    """Upload a blank form -> draft field spec + content hash (compile step 1)."""
    buf = await _read_pdf(form)
    fields = detect_mod.detect(buf)
    return {"source_hash": integrity.content_hash(buf), "fields": fields}


@app.post("/template")
async def build_template(form: UploadFile = File(...), map_json: str = Form(...)):
    """Blank form + reviewed map -> injected fillable template (compile step 2).

    If the map carries a source_hash pin, the upload must match it.
    """
    src = await _read_pdf(form)
    try:
        spec = json.loads(map_json)
    except ValueError:
        raise HTTPException(422, "map_json is not valid JSON")
    expected = spec.get("source_hash")
    if expected:
        try:
            integrity.verify(src, expected)
        except integrity.IntegrityError as e:
            raise HTTPException(409, str(e))
    out = io.BytesIO()
    counts = inject_mod.inject(src, spec, out)
    return Response(
        out.getvalue(),
        media_type="application/pdf",
        headers={
            "X-Content-Hash": integrity.content_hash(io.BytesIO(out.getvalue())),
            "X-Injected": json.dumps(counts),
        },
    )


@app.post("/fill")
async def fill_template(
    template: UploadFile = File(...),
    data: str = Form(...),
    expected_hash: str | None = Form(None),
    map_version: str | None = Form(None),
):
    """Injected template + data dict -> filled PDF + fill receipt (header)."""
    t0 = time.monotonic()
    src = await _read_pdf(template)
    try:
        values = json.loads(data)
    except ValueError:
        raise HTTPException(422, "data is not valid JSON")
    out = io.BytesIO()
    try:
        receipt = fill_mod.fill_data(src, values, out, expected_hash=expected_hash)
    except integrity.IntegrityError as e:
        raise HTTPException(409, str(e))
    receipt.update(
        map_version=map_version,
        processing_ms=round((time.monotonic() - t0) * 1000, 1),
        purged=True,  # nothing outlives this response
    )
    return Response(
        out.getvalue(),
        media_type="application/pdf",
        headers={"X-Fill-Receipt": json.dumps(receipt)},
    )
