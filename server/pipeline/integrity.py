"""Content-stream hashing — the revision pin behind every fill.

A map is frozen against a specific revision of a form. The pin is a SHA-256
over the page content streams only, which makes it stable across metadata
edits AND across AcroForm injection (injection adds widget annotations and
an /AcroForm catalog entry; it never touches the content streams). So the
flat source form and the injected template carry the same hash, and a fill
can always be checked against the map's pin no matter which artifact it is
given.
"""
import hashlib

from pypdf import PdfReader

PREFIX = "sha256:"


class IntegrityError(Exception):
    """The PDF does not match the revision the map was frozen against."""


def content_hash(pdf) -> str:
    """pdf: path or binary file-like. File-likes are rewound before and after."""
    if hasattr(pdf, "seek"):
        pdf.seek(0)
    reader = PdfReader(pdf)
    h = hashlib.sha256()
    for page in reader.pages:
        contents = page.get_contents()
        if contents is not None:
            h.update(contents.get_data())
    if hasattr(pdf, "seek"):
        pdf.seek(0)
    return PREFIX + h.hexdigest()


def verify(pdf, expected: str) -> str:
    actual = content_hash(pdf)
    if actual != expected:
        raise IntegrityError(
            f"form does not match the mapped revision (expected {expected}, got {actual}); "
            "refusing to fill"
        )
    return actual
