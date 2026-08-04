"""Billing tests: env gating and webhook tier flips — all offline."""
import hashlib
import hmac
import importlib
import json
import time

import pytest
from fastapi.testclient import TestClient

WEBHOOK_SECRET = "whsec_testsecret"
PRICE_SOLO = "price_solo_123"
PRICE_PRO = "price_pro_456"


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("UD_DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.delenv("API_JWT_SECRET", raising=False)
    import api.main as main
    importlib.reload(main)
    return TestClient(main.app)


@pytest.fixture()
def stripe_env(monkeypatch):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_x")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", WEBHOOK_SECRET)
    monkeypatch.setenv("STRIPE_PRICE_SOLO", PRICE_SOLO)
    monkeypatch.setenv("STRIPE_PRICE_PRO", PRICE_PRO)


def _signed(payload: dict) -> tuple[bytes, dict]:
    import stripe

    envelope = {"id": "evt_test", "object": "event",
                "api_version": stripe.api_version, **payload}
    body = json.dumps(envelope).encode()
    t = int(time.time())
    mac = hmac.new(WEBHOOK_SECRET.encode(), f"{t}.".encode() + body, hashlib.sha256)
    return body, {"stripe-signature": f"t={t},v1={mac.hexdigest()}"}


def test_billing_gated_off_without_env(client):
    assert client.post("/billing/checkout", json={"tier": "solo"}).status_code == 503
    assert client.post("/billing/portal").status_code == 503
    assert client.post("/billing/webhook", content=b"{}").status_code == 503


def test_webhook_rejects_bad_signature(client, stripe_env):
    r = client.post(
        "/billing/webhook", content=b"{}", headers={"stripe-signature": "t=1,v1=deadbeef"}
    )
    assert r.status_code == 400


def test_webhook_flips_tier_and_back(client, stripe_env):
    from api import store

    user = store.ensure_user({"sub": "dev-local", "email": "dev@localhost"})

    # 1) checkout completed: customer id gets attached to the user
    body, headers = _signed({
        "type": "checkout.session.completed",
        "data": {"object": {"client_reference_id": user["id"], "customer": "cus_42"}},
    })
    assert client.post("/billing/webhook", content=body, headers=headers).status_code == 200

    # 2) subscription active on the solo price: tier flips to solo
    body, headers = _signed({
        "type": "customer.subscription.created",
        "data": {"object": {
            "customer": "cus_42", "status": "active",
            "current_period_end": int(time.time()) + 86400,
            "items": {"data": [{"price": {"id": PRICE_SOLO}}]},
        }},
    })
    assert client.post("/billing/webhook", content=body, headers=headers).status_code == 200
    assert client.get("/me").json()["tier"] == "solo"
    assert client.get("/me").json()["limits"]["templates"] == 10

    # 3) subscription deleted: back to free
    body, headers = _signed({
        "type": "customer.subscription.deleted",
        "data": {"object": {
            "customer": "cus_42", "status": "canceled",
            "items": {"data": [{"price": {"id": PRICE_SOLO}}]},
        }},
    })
    assert client.post("/billing/webhook", content=body, headers=headers).status_code == 200
    assert client.get("/me").json()["tier"] == "free"


def test_unknown_customer_is_ignored(client, stripe_env):
    body, headers = _signed({
        "type": "customer.subscription.updated",
        "data": {"object": {
            "customer": "cus_stranger", "status": "active",
            "items": {"data": [{"price": {"id": PRICE_PRO}}]},
        }},
    })
    assert client.post("/billing/webhook", content=body, headers=headers).status_code == 200
    assert client.get("/me").json()["tier"] == "free"
