#!/usr/bin/env python3
"""Detect fill-in blanks and checkboxes in a flat PDF.

Emits a draft field spec (JSON) that a human reviews/renames before it is used
to inject AcroForm fields. Coordinates are pdfplumber-native: origin top-left,
y grows downward.

Blank detection is GLYPH-AGNOSTIC: a blank is a horizontal run of the SAME
glyph repeated many times on one baseline. Different form generators render
blanks as '_' on some pages and as a subset-font glyph that decodes to junk
(e.g. '(cid:66)') on others; keying on "a repeated glyph" catches both. The
label is the nearest text directly below the run (stacked forms) or
immediately to its left (inline forms).

Known gap (by design): checkboxes DRAWN as box strokes (not glyphs) are not
auto-detected — add them to the map by hand with a rect.
"""
import json
import re
import sys
from itertools import groupby

import pdfplumber

GAP_TOLERANCE = 3.0       # pt; max x-gap between adjacent glyphs in one run
BASELINE_TOLERANCE = 2.0  # pt; max diff in 'bottom' to be the same line
MIN_RUN = 4               # a blank is >= this many identical adjacent glyphs
MIN_WIDTH = 12.0          # pt; and at least this wide
LABEL_MAX_BELOW = 18.0    # pt; how far below a run to look for a stacked label
CHECKBOX_GLYPHS = {"☐", "□"}  # ballot box, white square


def _fill_runs_on_baseline(line_chars):
    """Runs of >=MIN_RUN identical adjacent glyphs = candidate blanks."""
    chars = sorted(line_chars, key=lambda c: c["x0"])
    runs = []
    for glyph, grp in groupby(chars, key=lambda c: c["text"]):
        grp = list(grp)
        if glyph == " " or len(grp) < MIN_RUN:
            continue
        seg = [grp[0]]  # split where the x-gap is too large to be one blank
        for c in grp[1:]:
            if c["x0"] - seg[-1]["x1"] <= GAP_TOLERANCE:
                seg.append(c)
            else:
                if len(seg) >= MIN_RUN:
                    runs.append(seg)
                seg = [c]
        if len(seg) >= MIN_RUN:
            runs.append(seg)
    return runs


def group_blanks(chars):
    by_line = {}
    for c in chars:
        by_line.setdefault(round(c["bottom"]), []).append(c)

    blanks = []
    for _, line_chars in sorted(by_line.items()):
        raw = sorted(_fill_runs_on_baseline(line_chars), key=lambda s: s[0]["x0"])
        for seg in raw:
            box = {
                "x0": seg[0]["x0"],
                "x1": seg[-1]["x1"],
                "top": min(c["top"] for c in seg),
                "bottom": max(c["bottom"] for c in seg),
            }
            # merge with the previous blank if it abuts on the same baseline
            if (
                blanks
                and abs(blanks[-1]["bottom"] - box["bottom"]) <= BASELINE_TOLERANCE
                and box["x0"] - blanks[-1]["x1"] <= GAP_TOLERANCE
            ):
                blanks[-1]["x1"] = box["x1"]
                blanks[-1]["top"] = min(blanks[-1]["top"], box["top"])
            else:
                blanks.append(box)
    return [b for b in blanks if (b["x1"] - b["x0"]) >= MIN_WIDTH]


def label_below(run, words):
    """Nearest word-cluster directly below a run, within LABEL_MAX_BELOW."""
    cands = [
        w
        for w in words
        if 0 < (w["top"] - run["bottom"]) <= LABEL_MAX_BELOW
        and w["x1"] > run["x0"] - 5
        and w["x0"] < run["x1"] + 5
    ]
    if not cands:
        return ""
    row_top = min(w["top"] for w in cands)
    row = sorted(
        (w for w in cands if abs(w["top"] - row_top) <= BASELINE_TOLERANCE),
        key=lambda w: w["x0"],
    )
    return " ".join(w["text"] for w in row)


def label_left(run, words):
    """Text immediately to the left of a run on the same baseline (inline forms)."""
    cands = [
        w
        for w in words
        if abs((w["top"] + w["bottom"]) / 2 - (run["top"] + run["bottom"]) / 2) <= 5
        and w["x1"] <= run["x0"] + 2
        and (run["x0"] - w["x1"]) <= 120
    ]
    cands.sort(key=lambda w: w["x0"])
    return " ".join(w["text"] for w in cands[-6:])


def slugify(label, page, idx):
    s = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
    return s or f"p{page}_field_{idx}"


def detect(src):
    """src: path or binary file-like. Returns the draft field list."""
    fields = []
    with pdfplumber.open(src) as pdf:
        for pno, page in enumerate(pdf.pages):
            chars = page.chars
            words = page.extract_words(use_text_flow=False)
            for run in group_blanks(chars):
                lbl = label_below(run, words) or label_left(run, words)
                fields.append(
                    {
                        "name": None,  # set during review
                        "guessed_name": slugify(lbl, pno, len(fields)),
                        "type": "text",
                        "page": pno,
                        "label": lbl,
                        "rect": [round(run["x0"], 1), round(run["top"], 1),
                                 round(run["x1"], 1), round(run["bottom"], 1)],
                        "page_width": round(page.width, 1),
                        "page_height": round(page.height, 1),
                    }
                )
            for c in chars:
                if c["text"] in CHECKBOX_GLYPHS:
                    fields.append(
                        {
                            "name": None,
                            "guessed_name": f"p{pno}_checkbox_{len(fields)}",
                            "type": "checkbox",
                            "page": pno,
                            "label": "",
                            "rect": [round(c["x0"], 1), round(c["top"], 1),
                                     round(c["x1"], 1), round(c["bottom"], 1)],
                            "page_width": round(page.width, 1),
                            "page_height": round(page.height, 1),
                        }
                    )
    if hasattr(src, "seek"):
        src.seek(0)
    return fields


if __name__ == "__main__":
    out = detect(sys.argv[1])
    print(json.dumps(out, indent=2))
    print(f"\n# {len(out)} candidate fields in {sys.argv[1]}", file=sys.stderr)
