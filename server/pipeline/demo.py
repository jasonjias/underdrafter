#!/usr/bin/env python3
"""Generate the fictitious demo form + frozen map + sample data.

The demo form is an invented "Maker Guild Tool Library" equipment-loan
request. It exists so the pipeline can be exercised, tested, and demoed
end-to-end without any real form content in the repo — this repo must
never contain anyone's licensed forms.

    python3 -m pipeline.demo /tmp/demo

Because the generator knows exactly where it draws every blank, it emits
the reviewed map directly (no human review step) — one source of truth
for both the pixels and the rects.
"""
import json
import pathlib
import sys

from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as rl_canvas

from . import inject, integrity

W, H = letter  # 612 x 792 pt
FONT, SIZE = "Helvetica", 10

TEXT_ROWS = [
    # name, label, baseline-y (from bottom), blank-x, underscore count
    # rows >=34pt apart so the label heuristics resolve left, not below
    ("member_name", "Member name:", 660, 165, 40),
    ("email", "Email:", 626, 165, 40),
    ("phone", "Phone:", 592, 165, 25),
    ("equipment", "Equipment requested:", 558, 185, 36),
    ("loan_date", "Loan date:", 524, 165, 18),
    ("return_date", "Return date:", 490, 165, 18),
]
CHECKBOX_ROWS = [
    # drawn as stroked boxes — the detector's known gap; hand-added to the map
    ("agree_terms", "I agree to the loan terms and care guidelines.", 450),
    ("first_loan", "This is my first equipment loan.", 426),
]
SIGNATURE_ROWS = [
    # name, label, y, blank-x, underscores, is_signature
    ("member_signature", "Member signature:", 380, 185, 30, True),
    ("date_signed", "Date:", 346, 165, 14, False),
]

SAMPLE = {
    "member_name": "Rosa Delgado",
    "email": "rosa@example.org",
    "phone": "(555) 010-7788",
    "equipment": "Benchtop drill press",
    "loan_date": "2026-08-10",
    "return_date": "2026-08-24",
    "agree_terms": True,
    "first_loan": False,
    "date_signed": "2026-08-10",
    # member_signature intentionally absent: sig fields are for people, not data
}


def _blank_rect(x, y, n):
    """Map rect (pdfplumber top-left coords) for n underscores at baseline y."""
    wid = stringWidth("_" * n, FONT, SIZE)
    return [round(x, 1), round(H - y - 8, 1), round(x + wid, 1), round(H - y + 2, 1)]


def build(outdir):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    form_path = outdir / "demo-form.pdf"

    c = rl_canvas.Canvas(str(form_path), pagesize=letter)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, 730, "Maker Guild Tool Library")
    c.setFont(FONT, SIZE)
    c.drawString(72, 712, "Equipment Loan Request — fictitious demo form")

    fields = []
    for name, label, y, xb, n in TEXT_ROWS:
        c.drawString(72, y, label)
        c.drawString(xb, y, "_" * n)
        fields.append(
            {"name": name, "type": "text", "page": 0, "label": label,
             "rect": _blank_rect(xb, y, n),
             "page_width": round(W, 1), "page_height": round(H, 1)}
        )
    for name, label, y in CHECKBOX_ROWS:
        c.rect(72, y, 10, 10)
        c.drawString(88, y + 1, label)
        fields.append(
            {"name": name, "type": "checkbox", "page": 0, "label": label,
             "rect": [72.0, round(H - y - 10, 1), 82.0, round(H - y, 1)],
             "page_width": round(W, 1), "page_height": round(H, 1)}
        )
    for name, label, y, xb, n, is_sig in SIGNATURE_ROWS:
        c.drawString(72, y, label)
        c.drawString(xb, y, "_" * n)
        f = {"name": name, "type": "text", "page": 0, "label": label,
             "rect": _blank_rect(xb, y, n),
             "page_width": round(W, 1), "page_height": round(H, 1)}
        if is_sig:
            f.update(sig=True, signer="member", sig_kind="sign")
        fields.append(f)
    c.showPage()
    c.save()

    spec = {
        "form": "demo-loan",
        "version": "1",
        "source_hash": integrity.content_hash(str(form_path)),
        "fields": fields,
    }
    map_path = outdir / "demo-map.json"
    map_path.write_text(json.dumps(spec, indent=2))

    template_path = outdir / "demo-template.pdf"
    inject.inject(str(form_path), spec, str(template_path))

    sample_path = outdir / "demo-sample.json"
    sample_path.write_text(json.dumps(SAMPLE, indent=2))

    return {"form": form_path, "map": map_path,
            "template": template_path, "sample": sample_path}


if __name__ == "__main__":
    for k, v in build(sys.argv[1] if len(sys.argv) > 1 else "demo-out").items():
        print(f"{k}: {v}")
