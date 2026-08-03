#!/usr/bin/env python3
"""Compute e-signature tab positions from a map's `sig` fields.

Pure logic, no network: given one or more specs in order (with per-form page
counts when merged), emit one tab per signature/initials field with its
absolute page and top-left position in PDF points — which is exactly
DocuSign's tab coordinate system (72dpi, origin top-left), so map rects
transfer 1:1. This is differentiator #4: the same map that fills the form
places the signature tabs.

Signer routing is explicit data, never inferred: a sig field carries
  {"sig": true, "signer": "<role>", "sig_kind": "sign" | "initial"}
`signer` defaults to "signer1"; `sig_kind` defaults by field name
("initial" in the name -> initial stamp, else sign stamp).
"""

# DocuSign anchors a tab at the TOP-LEFT of its stamp graphic, while map
# rects mark the top of the signature line itself — so stamps are raised to
# sit on (not under) the line. Tuned against real envelopes.
SIGN_SCALE = 0.7
SIGN_DY = -17
INITIAL_SCALE = 0.6
INITIAL_DY = -12
X_NUDGE = 4  # slight inset from the line's left edge


def map_tabs(spec, page_offset=0, include_signers=None):
    """Tabs for a single spec. Returns [{signer, kind, page (1-based),
    x, y (PDF points from top-left), field, form}]."""
    tabs = []
    form = spec.get("form", "?")
    for f in spec.get("fields", []):
        if not f.get("sig"):
            continue
        signer = f.get("signer", "signer1")
        if include_signers is not None and signer not in include_signers:
            continue
        x0, top, _x1, _bottom = f["rect"]
        kind = f.get("sig_kind") or ("initial" if "initial" in f["name"] else "sign")
        dy = INITIAL_DY if kind == "initial" else SIGN_DY
        tabs.append(
            {
                "signer": signer,
                "kind": kind,
                "page": page_offset + f["page"] + 1,
                "x": round(x0) + X_NUDGE,
                "y": max(0, round(top) + dy),
                "field": f["name"],
                "form": form,
            }
        )
    return tabs


def packet_tabs(specs_in_order, include_signers=None):
    """specs_in_order: iterable of (spec_dict, page_count) for a merged doc."""
    tabs = []
    offset = 0
    for spec, page_count in specs_in_order:
        tabs.extend(map_tabs(spec, page_offset=offset, include_signers=include_signers))
        offset += page_count
    return tabs
