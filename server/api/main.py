"""UnderDrafter API — the stateless HTTP skin.

Documents never touch disk: uploads are processed in memory and results are
returned in the response. Request bodies are never logged (uvicorn access
logs are fine; payloads never). The ONLY server-side state is the SQLite
store (accounts, maps, tiers, usage) — see store.py.

pipeline/ never imports this package; the dependency arrow is one-way.
"""
import atexit
import io
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from posthog import Posthog

from pipeline import detect as detect_mod
from pipeline import fill as fill_mod
from pipeline import inject as inject_mod
from pipeline import integrity

from . import auth, billing, store, tiers
from .config import get_settings

MAX_BYTES = 25 * 1024 * 1024  # 25MB upload ceiling


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and flush the shared PostHog client."""
    settings = get_settings()
    posthog_client = None

    if settings.posthog_project_token and settings.posthog_host:
        posthog_client = Posthog(
            settings.posthog_project_token,
            host=settings.posthog_host,
            enable_exception_autocapture=True,
        )
        app.state.posthog_client = posthog_client
        atexit.register(posthog_client.shutdown)
    elif settings.debug:
        missing_key = (
            "POSTHOG_PROJECT_TOKEN"
            if not settings.posthog_project_token
            else "POSTHOG_HOST"
        )
        raise RuntimeError(
            f"{missing_key} variable required by PostHog is missing or un-configured, "
            f"this causes events to be silently missed. This error stops appearing "
            f"once {missing_key} is configured"
        )

    yield

    if posthog_client:
        posthog_client.shutdown()


app = FastAPI(title="UnderDrafter", version="0.1.0", lifespan=lifespan)
app.include_router(billing.router)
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
    return {"api": "ok", "stateless": True, "auth": "on" if os.environ.get("API_JWT_SECRET") else "off"}


@app.get("/me")
def me(claims: dict = Depends(auth.require_user)):
    user = store.ensure_user(claims)
    tier = store.get_tier(user["id"])
    month = store.current_month()
    return {
        "user": {"id": user["id"], "email": user["email"], "name": user["name"]},
        "tier": tier,
        "limits": tiers.limits_for(tier),
        "usage": {
            "templates": store.count_maps(user["id"]),
            "fills_this_month": store.fill_count(user["id"], month),
        },
    }


# ---- maps: the portable, versioned, hash-pinned field maps ----

@app.get("/maps")
def list_maps(claims: dict = Depends(auth.require_user)):
    user = store.ensure_user(claims)
    return {"maps": store.list_maps(user["id"])}


@app.post("/maps")
def create_map(
    payload: dict = Body(...),
    claims: dict = Depends(auth.require_user),
):
    user = store.ensure_user(claims)
    name = (payload.get("name") or "").strip()
    spec = payload.get("spec")
    if not name or not isinstance(spec, dict) or "fields" not in spec:
        raise HTTPException(422, "payload needs {name, spec:{fields:[...]}}")
    tier = store.get_tier(user["id"])
    cap = tiers.limits_for(tier)["templates"]
    if cap is not None and store.count_maps(user["id"]) >= cap:
        raise HTTPException(
            402,
            f"the {tier} tier includes {cap} template{'s' if cap != 1 else ''} — "
            "upgrade to add more",
        )
    return store.create_map(user["id"], name, spec)


@app.get("/maps/{map_id}")
def get_map(map_id: str, claims: dict = Depends(auth.require_user)):
    user = store.ensure_user(claims)
    m = store.get_map(user["id"], map_id)
    if not m:
        raise HTTPException(404, "no such map")
    return m


@app.put("/maps/{map_id}")
def update_map(
    map_id: str,
    payload: dict = Body(...),
    claims: dict = Depends(auth.require_user),
):
    user = store.ensure_user(claims)
    m = store.update_map(
        user["id"], map_id,
        name=payload.get("name"), spec=payload.get("spec"),
    )
    if not m:
        raise HTTPException(404, "no such map")
    return m


@app.delete("/maps/{map_id}")
def delete_map(map_id: str, claims: dict = Depends(auth.require_user)):
    user = store.ensure_user(claims)
    if not store.delete_map(user["id"], map_id):
        raise HTTPException(404, "no such map")
    return {"deleted": map_id}


# ---- the stateless document endpoints ----

@app.post("/detect")
async def detect_blanks(
    form: UploadFile = File(...),
    claims: dict = Depends(auth.require_user),
):
    """Upload a blank form -> draft field spec + content hash (compile step 1)."""
    store.ensure_user(claims)
    buf = await _read_pdf(form)
    fields = detect_mod.detect(buf)
    return {"source_hash": integrity.content_hash(buf), "fields": fields}


@app.post("/template")
async def build_template(
    form: UploadFile = File(...),
    map_json: str = Form(...),
    claims: dict = Depends(auth.require_user),
):
    """Blank form + reviewed map -> injected fillable template (compile step 2).

    If the map carries a source_hash pin, the upload must match it.
    """
    store.ensure_user(claims)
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
    map_id: str | None = Form(None),
    claims: dict = Depends(auth.require_user),
):
    """Injected template + data dict -> filled PDF + fill receipt (header).

    Metered per user per month; over-cap fills are refused server-side.
    If map_id is given, the stored map supplies the revision pin and its
    version appears on the receipt.
    """
    t0 = time.monotonic()
    user = store.ensure_user(claims)
    tier = store.get_tier(user["id"])
    month = store.current_month()
    cap = tiers.limits_for(tier)["fills_per_month"]
    if cap is not None and store.fill_count(user["id"], month) >= cap:
        raise HTTPException(
            429, f"monthly fill limit reached ({cap} on the {tier} tier)"
        )

    map_version = None
    if map_id:
        m = store.get_map(user["id"], map_id, with_spec=False)
        if not m:
            raise HTTPException(404, "no such map")
        expected_hash = expected_hash or m["source_hash"]
        map_version = m["version"]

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

    store.bump_fills(user["id"], month)
    receipt.update(
        map_id=map_id,
        map_version=map_version,
        processing_ms=round((time.monotonic() - t0) * 1000, 1),
        purged=True,  # nothing outlives this response
    )
    return Response(
        out.getvalue(),
        media_type="application/pdf",
        headers={"X-Fill-Receipt": json.dumps(receipt)},
    )
