"""API tests: auth gating, maps CRUD, tier caps, fill metering."""
import importlib
import io
import json
import time

import jwt
import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("UD_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("API_JWT_SECRET", raising=False)
    import api.main as main
    importlib.reload(main)
    return main


@pytest.fixture()
def client(env):
    return TestClient(env.app)


@pytest.fixture(scope="session")
def demo(tmp_path_factory):
    from pipeline import demo as demo_mod
    return demo_mod.build(tmp_path_factory.mktemp("demo"))


def _spec(demo):
    return json.loads(demo["map"].read_text())


def test_open_mode_me(client):
    r = client.get("/me")
    assert r.status_code == 200
    body = r.json()
    assert body["user"]["id"] == "dev-local"
    assert body["tier"] == "free"
    assert body["usage"] == {"templates": 0, "fills_this_month": 0}


def test_map_crud_and_template_cap(client, demo):
    spec = _spec(demo)
    r = client.post("/maps", json={"name": "loan form", "spec": spec})
    assert r.status_code == 200
    mid = r.json()["id"]
    assert r.json()["version"] == 1
    assert r.json()["source_hash"] == spec["source_hash"]

    # free tier = 1 template: second create refuses server-side
    r2 = client.post("/maps", json={"name": "another", "spec": spec})
    assert r2.status_code == 402

    # update with a new spec bumps the version
    r3 = client.put(f"/maps/{mid}", json={"spec": spec})
    assert r3.status_code == 200 and r3.json()["version"] == 2

    assert client.get("/maps").json()["maps"][0]["id"] == mid
    assert client.delete(f"/maps/{mid}").status_code == 200
    assert client.get(f"/maps/{mid}").status_code == 404


def test_fill_metering_and_receipt(client, demo):
    spec = _spec(demo)
    mid = client.post("/maps", json={"name": "loan", "spec": spec}).json()["id"]
    data = demo["sample"].read_text()
    with open(demo["template"], "rb") as fh:
        r = client.post(
            "/fill",
            files={"template": ("t.pdf", fh, "application/pdf")},
            data={"data": data, "map_id": mid},
        )
    assert r.status_code == 200
    receipt = json.loads(r.headers["X-Fill-Receipt"])
    assert receipt["hash_verified"] is True          # pin came from the stored map
    assert receipt["map_version"] == 1
    assert client.get("/me").json()["usage"]["fills_this_month"] == 1


def test_fill_cap_refuses(client, demo, monkeypatch):
    from api import store
    user = store.ensure_user({"sub": "dev-local", "email": "dev@localhost"})
    month = store.current_month()
    for _ in range(25):
        store.bump_fills(user["id"], month)
    with open(demo["template"], "rb") as fh:
        r = client.post(
            "/fill",
            files={"template": ("t.pdf", fh, "application/pdf")},
            data={"data": "{}"},
        )
    assert r.status_code == 429


def test_auth_enforced_when_secret_set(env, monkeypatch, demo):
    monkeypatch.setenv("API_JWT_SECRET", "test-secret")
    client = TestClient(env.app)

    assert client.get("/me").status_code == 401                      # no token
    bad = jwt.encode({"sub": "x", "exp": int(time.time()) + 60}, "wrong", algorithm="HS256")
    assert client.get("/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401

    good = jwt.encode(
        {"sub": "user-1", "email": "u1@example.org", "name": "U One",
         "exp": int(time.time()) + 60},
        "test-secret", algorithm="HS256",
    )
    r = client.get("/me", headers={"Authorization": f"Bearer {good}"})
    assert r.status_code == 200
    assert r.json()["user"]["id"] == "user-1"

    expired = jwt.encode(
        {"sub": "user-1", "exp": int(time.time()) - 10},
        "test-secret", algorithm="HS256",
    )
    assert client.get("/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
