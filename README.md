# UnderDrafter

Stateless, bring-your-own-forms PDF filling.

You bring your own blank PDF forms, create and own your field mappings, and
fill deterministically. UnderDrafter provides no forms, reviews nothing,
stores no documents, and gives no domain advice.

**Positioning:** DocSpring's primitive, Anvil's usability, CloudConvert's
statelessness — with portable maps.

## How it works

Two loops:

1. **Compile once** — upload a blank form, auto-detect its fill-in blanks
   and checkboxes, review/name the fields, and freeze a versioned JSON map
   pinned to the form's content hash.
2. **Fill forever** — every fill is a deterministic
   `{field_name: value} → PDF` operation against that map. Same input,
   same output, every time.

## Differentiators

1. **"We don't store your documents"** — literally true. Fills process in
   memory; the filled PDF is returned in the response and purged in seconds.
   Maps and account data are the only server-side state.
2. **Portable maps** — your field maps are plain JSON, export/import free
   at every tier.
3. **Hash-pinned fills** — a fill refuses to run if the form doesn't match
   the mapped revision (content-stream hash, stable across metadata edits).
4. **One map drives fill AND e-sign tab placement** — the same rects that
   fill the form place your DocuSign signature/initial tabs.
5. **Fill receipts** — every fill returns a receipt: form hash verified,
   map version, fields filled, processing time, purge confirmation.

## Layout

```
web/          Next.js app → Vercel: landing, auth (Supabase, env-gated),
              dashboard (map editor coming online)
server/
  api/        stateless FastAPI skin — knows HTTP, never touches disk
  pipeline/   pure engine — detect, inject, fill, integrity, tabs, merge
```

Run both locally with `./run.sh` (API :8000 + web :3000).

`pipeline/` never imports `api/` or FastAPI; it is importable and testable
with no web layer installed.

## Quickstart

```bash
cd server
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -e .
.venv/bin/pytest ../tests          # end-to-end on a generated demo form
.venv/bin/uvicorn api.main:app --port 8000
```

Try it against the built-in fictitious demo form (no real form content in
this repo, ever):

```bash
.venv/bin/python -m pipeline.demo /tmp/demo    # writes form, map, sample data
curl -s -X POST localhost:8000/fill \
  -F "template=@/tmp/demo/demo-template.pdf" \
  -F "data=</tmp/demo/demo-sample.json;type=application/json" \
  -o /tmp/demo/filled.pdf -D - | grep -i x-fill-receipt
```

## Roadmap

- Accounts + tiers (Supabase auth, server-side enforcement)
- Stripe subscriptions (hosted Checkout + Customer Portal, webhook-driven)
- Map editor UI (upload → review detected fields → freeze map)
- DocuSign handoff (user's own account via OAuth; envelopes bill to them)
- Proof sheets & batch fill (CSV/JSON)
