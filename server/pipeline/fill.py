#!/usr/bin/env python3
"""Deterministically fill an injected (AcroForm) PDF from a data dict.

    python3 -m pipeline.fill template.pdf data.json out.pdf

Text fields take a string. Checkbox fields take a truthy value (true / "Yes" /
1) to check, falsy/absent to leave unchecked. Unknown data keys are reported
in the result; missing fields are left as-is, never guessed.
"""
import json
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

from . import integrity

ON = "/Yes"
TRUTHY = {True, 1, "1", "yes", "Yes", "YES", "true", "True", "on", "x", "X", ON}


def fill_data(acro_pdf, data, dst, expected_hash=None):
    """Fill from a dict; src/dst are paths or binary file-likes (e.g. BytesIO).

    If expected_hash is given, the PDF's content hash is verified first and
    IntegrityError is raised on mismatch — the fill never runs.
    Returns a receipt dict: fields filled, unknown keys, hash.
    """
    form_hash = (
        integrity.verify(acro_pdf, expected_hash)
        if expected_hash
        else integrity.content_hash(acro_pdf)
    )

    reader = PdfReader(acro_pdf)
    writer = PdfWriter()
    writer.append(reader)

    flds = reader.get_fields() or {}
    known = set(flds.keys())
    unknown = sorted(k for k in data if k not in known)

    checkbox_names = {k for k, v in flds.items() if v.get("/FT") == "/Btn"}
    text_values = {
        k: str(v) for k, v in data.items() if k in known and k not in checkbox_names
    }

    for page in writer.pages:
        if text_values:
            writer.update_page_form_field_values(page, text_values, auto_regenerate=False)
        for annot in page.get("/Annots", []):
            obj = annot.get_object()
            name = obj.get("/T")
            if name in checkbox_names and name in data:
                state = NameObject(ON if data[name] in TRUTHY else "/Off")
                obj[NameObject("/V")] = state
                obj[NameObject("/AS")] = state

    if hasattr(dst, "write"):
        writer.write(dst)
    else:
        with open(dst, "wb") as fh:
            writer.write(fh)

    n_chk = sum(1 for k in data if k in checkbox_names)
    return {
        "form_hash": form_hash,
        "hash_verified": expected_hash is not None,
        "filled_text": len(text_values),
        "filled_checkbox": n_chk,
        "total_fields": len(known),
        "unknown_keys": unknown,
    }


def fill(acro_pdf, data_path, dst, expected_hash=None):
    return fill_data(acro_pdf, json.load(open(data_path)), dst, expected_hash)


if __name__ == "__main__":
    receipt = fill(sys.argv[1], sys.argv[2], sys.argv[3])
    print(json.dumps(receipt, indent=2))
