#!/usr/bin/env python3
"""Merge several PDFs into one document, in order.

Pure pypdf; no web imports. Input: list of open binary streams or paths.
"""
from pypdf import PdfReader, PdfWriter


def merge(sources, dst):
    """sources: iterable of paths or file-likes; dst: path or file-like."""
    writer = PdfWriter()
    for src in sources:
        writer.append(PdfReader(src))
    if hasattr(dst, "write"):
        writer.write(dst)
    else:
        with open(dst, "wb") as fh:
            writer.write(fh)
