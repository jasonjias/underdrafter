#!/usr/bin/env python3
"""Inject AcroForm fields into a flat PDF from a reviewed field spec.

The compile step: converts a flat form into a true fillable PDF. Afterward
every fill is a deterministic {field_name: value} -> PDF operation (fill.py).
Injection only adds widget annotations — page content streams are untouched,
so the source form and the injected template share the same content hash
(see integrity.py).

Supports two field types in the spec:
  {"type": "text",     ...}  -> /Tx  text field
  {"type": "checkbox", ...}  -> /Btn checkbox (on-state name "/Yes")

Spec rects are pdfplumber top-left coords; PDF widget /Rect is bottom-left, so
we flip y using page_height.
"""
import json
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    BooleanObject,
    DecodedStreamObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    NumberObject,
    TextStringObject,
)

FONT_SIZE = 9
ON = "/Yes"


def _flip(rect, page_height, pad_top=2.0, pad_bottom=2.0):
    x0, top, x1, bottom = rect
    return [
        FloatObject(x0),
        FloatObject(page_height - bottom - pad_bottom),
        FloatObject(x1),
        FloatObject(page_height - top + pad_top),
    ]


def _text_widget(writer, f, page):
    return DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Tx"),
            NameObject("/T"): TextStringObject(f["name"]),
            NameObject("/Ff"): NumberObject(0),
            NameObject("/Rect"): ArrayObject(_flip(f["rect"], f["page_height"])),
            NameObject("/DA"): TextStringObject(f"/Helv {FONT_SIZE} Tf 0 g"),
            NameObject("/F"): NumberObject(4),  # print
            NameObject("/P"): page.indirect_reference,
            NameObject("/V"): TextStringObject(""),
        }
    )


def _form_xobject(writer, w, h, content):
    xo = DecodedStreamObject()
    xo.set_data(content)
    xo[NameObject("/Type")] = NameObject("/XObject")
    xo[NameObject("/Subtype")] = NameObject("/Form")
    xo[NameObject("/FormType")] = NumberObject(1)
    xo[NameObject("/BBox")] = ArrayObject(
        [FloatObject(0), FloatObject(0), FloatObject(w), FloatObject(h)]
    )
    xo[NameObject("/Resources")] = DictionaryObject()
    return writer._add_object(xo)


def _checkbox_widget(writer, f, page):
    rect = _flip(f["rect"], f["page_height"], pad_top=0.5, pad_bottom=0.5)
    w = float(rect[2]) - float(rect[0])
    h = float(rect[3]) - float(rect[1])
    # a check mark drawn as two strokes, in box-local coords (origin bottom-left)
    check = (
        f"q 0.8 w 0 G {0.20*w:.2f} {0.52*h:.2f} m "
        f"{0.42*w:.2f} {0.26*h:.2f} l {0.82*w:.2f} {0.80*h:.2f} l S Q"
    ).encode()
    on_ap = _form_xobject(writer, w, h, check)
    off_ap = _form_xobject(writer, w, h, b"")
    return DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Btn"),
            NameObject("/T"): TextStringObject(f["name"]),
            NameObject("/Ff"): NumberObject(0),
            NameObject("/Rect"): ArrayObject(rect),
            NameObject("/F"): NumberObject(4),
            NameObject("/P"): page.indirect_reference,
            NameObject("/AS"): NameObject("/Off"),
            NameObject("/V"): NameObject("/Off"),
            NameObject("/DA"): TextStringObject("/ZaDb 0 Tf 0 g"),
            NameObject("/AP"): DictionaryObject(
                {
                    NameObject("/N"): DictionaryObject(
                        {NameObject(ON): on_ap, NameObject("/Off"): off_ap}
                    )
                }
            ),
        }
    )


def inject(src, spec, dst):
    """src/dst: paths or binary file-likes; spec: dict or path to JSON."""
    if not isinstance(spec, dict):
        spec = json.load(open(spec))
    reader = PdfReader(src)
    writer = PdfWriter()
    writer.append(reader)

    field_refs = []
    for f in spec["fields"]:
        page = writer.pages[f["page"]]
        if f["type"] == "checkbox":
            widget = _checkbox_widget(writer, f, page)
        else:
            widget = _text_widget(writer, f, page)
        ref = writer._add_object(widget)
        field_refs.append(ref)
        if "/Annots" in page:
            page[NameObject("/Annots")].append(ref)
        else:
            page[NameObject("/Annots")] = ArrayObject([ref])

    helv = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
            NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
        }
    )
    zadb = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/ZapfDingbats"),
        }
    )
    dr = DictionaryObject(
        {
            NameObject("/Font"): DictionaryObject(
                {
                    NameObject("/Helv"): writer._add_object(helv),
                    NameObject("/ZaDb"): writer._add_object(zadb),
                }
            )
        }
    )
    acroform = DictionaryObject(
        {
            NameObject("/Fields"): ArrayObject(field_refs),
            NameObject("/DA"): TextStringObject(f"/Helv {FONT_SIZE} Tf 0 g"),
            NameObject("/DR"): dr,
            NameObject("/NeedAppearances"): BooleanObject(True),
        }
    )
    writer._root_object[NameObject("/AcroForm")] = writer._add_object(acroform)

    if hasattr(dst, "write"):
        writer.write(dst)
    else:
        with open(dst, "wb") as fh:
            writer.write(fh)
    n_txt = sum(1 for f in spec["fields"] if f["type"] != "checkbox")
    return {"injected_text": n_txt, "injected_checkbox": len(field_refs) - n_txt}


if __name__ == "__main__":
    print(inject(sys.argv[1], sys.argv[2], sys.argv[3]))
