"""End-to-end pipeline tests against the generated fictitious demo form."""
import io
import json

import pytest
from pypdf import PdfReader

from pipeline import demo, detect, fill, integrity, tabs


@pytest.fixture(scope="module")
def artifacts(tmp_path_factory):
    return demo.build(tmp_path_factory.mktemp("demo"))


def test_detect_finds_text_blanks(artifacts):
    fields = detect.detect(str(artifacts["form"]))
    text = [f for f in fields if f["type"] == "text"]
    assert len(text) >= 8  # 6 info rows + signature + date
    labels = " ".join(f["label"] for f in text).lower()
    assert "member name" in labels


def test_hash_stable_across_injection(artifacts):
    src_hash = integrity.content_hash(str(artifacts["form"]))
    tpl_hash = integrity.content_hash(str(artifacts["template"]))
    assert src_hash == tpl_hash
    spec = json.loads(artifacts["map"].read_text())
    assert spec["source_hash"] == src_hash


def test_fill_roundtrip(artifacts):
    spec = json.loads(artifacts["map"].read_text())
    data = json.loads(artifacts["sample"].read_text())
    out = io.BytesIO()
    receipt = fill.fill_data(
        str(artifacts["template"]), data, out, expected_hash=spec["source_hash"]
    )
    assert receipt["hash_verified"] is True
    assert receipt["unknown_keys"] == []
    assert receipt["filled_text"] == 7  # 6 info rows + date_signed
    assert receipt["filled_checkbox"] == 2

    out.seek(0)
    flds = PdfReader(out).get_fields()
    assert flds["member_name"].get("/V") == data["member_name"]
    assert flds["agree_terms"].get("/V") == "/Yes"
    assert flds["first_loan"].get("/V") == "/Off"
    assert not flds["member_signature"].get("/V")  # sig lines are never data-filled


def test_fill_refuses_wrong_revision(artifacts):
    with pytest.raises(integrity.IntegrityError):
        fill.fill_data(
            str(artifacts["template"]), {}, io.BytesIO(),
            expected_hash="sha256:" + "0" * 64,
        )


def test_tabs_from_map(artifacts):
    spec = json.loads(artifacts["map"].read_text())
    t = tabs.map_tabs(spec)
    assert len(t) == 1
    (tab,) = t
    assert tab["signer"] == "member"
    assert tab["kind"] == "sign"
    assert tab["page"] == 1
    sig = next(f for f in spec["fields"] if f.get("sig"))
    assert tab["x"] == round(sig["rect"][0]) + tabs.X_NUDGE
