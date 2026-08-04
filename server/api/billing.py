"""Stripe billing — env-gated, zero billing UI of our own.

Required env: STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET, STRIPE_PRICE_SOLO,
STRIPE_PRICE_PRO. With any missing, every /billing route returns 503 and
the product simply runs free-tier only.

Money flow: /billing/checkout sends the user to Stripe-hosted Checkout;
Stripe calls /billing/webhook (signature-verified) and THAT is the only
writer of tiers; /billing/portal sends the user to the Stripe-hosted
Customer Portal for upgrades/cancels/card changes. Tier ENFORCEMENT lives
in store/tiers and never trusts the frontend — Stripe is only the money
pipe.
"""
import os

from fastapi import APIRouter, Body, Depends, HTTPException, Request

from . import auth, store

router = APIRouter(prefix="/billing")

KEYS = (
    "STRIPE_SECRET_KEY",
    "STRIPE_WEBHOOK_SECRET",
    "STRIPE_PRICE_SOLO",
    "STRIPE_PRICE_PRO",
)


def _cfg() -> dict | None:
    cfg = {k: os.environ.get(k) for k in KEYS}
    return cfg if all(cfg.values()) else None


def _require_cfg() -> dict:
    cfg = _cfg()
    if not cfg:
        raise HTTPException(503, "billing is not configured")
    return cfg


def _stripe():
    import stripe

    stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
    return stripe


def _web() -> str:
    return os.environ.get("WEB_BASE_URL", "http://localhost:3000")


def _tier_for_price(cfg: dict, price_id: str | None) -> str | None:
    if price_id == cfg["STRIPE_PRICE_SOLO"]:
        return "solo"
    if price_id == cfg["STRIPE_PRICE_PRO"]:
        return "pro"
    return None


@router.post("/checkout")
def checkout(
    payload: dict = Body(...),
    claims: dict = Depends(auth.require_user),
):
    """Create a Stripe Checkout session for solo/pro; returns its URL."""
    cfg = _require_cfg()
    tier = payload.get("tier")
    price = {"solo": cfg["STRIPE_PRICE_SOLO"], "pro": cfg["STRIPE_PRICE_PRO"]}.get(tier)
    if not price:
        raise HTTPException(422, "tier must be 'solo' or 'pro'")
    user = store.ensure_user(claims)
    sub = store.get_subscription(user["id"])
    stripe = _stripe()
    kwargs = (
        {"customer": sub["stripe_customer_id"]}
        if sub and sub.get("stripe_customer_id")
        else {"customer_email": user["email"]}
    )
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": price, "quantity": 1}],
        client_reference_id=user["id"],
        success_url=f"{_web()}/dashboard?billing=success",
        cancel_url=f"{_web()}/dashboard?billing=cancelled",
        allow_promotion_codes=True,
        **kwargs,
    )
    return {"url": session.url}


@router.post("/portal")
def portal(claims: dict = Depends(auth.require_user)):
    """Stripe-hosted Customer Portal (card, plan changes, cancel)."""
    _require_cfg()
    user = store.ensure_user(claims)
    sub = store.get_subscription(user["id"])
    if not sub or not sub.get("stripe_customer_id"):
        raise HTTPException(404, "no billing account yet — upgrade first")
    stripe = _stripe()
    session = stripe.billing_portal.Session.create(
        customer=sub["stripe_customer_id"],
        return_url=f"{_web()}/dashboard",
    )
    return {"url": session.url}


@router.post("/webhook")
async def webhook(request: Request):
    """Stripe -> us. Signature-verified; the only writer of tiers.

    checkout.session.completed        -> remember the customer id
    customer.subscription.created/    -> set tier from the price, or drop
      updated/deleted                    to free when inactive/deleted
    """
    cfg = _require_cfg()
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    import stripe

    try:
        event = stripe.Webhook.construct_event(
            payload, signature, cfg["STRIPE_WEBHOOK_SECRET"]
        )
    except Exception:
        raise HTTPException(400, "bad webhook signature")

    def g(o, key, default=None):
        # StripeObject supports item access but not .get()
        try:
            return o[key]
        except (KeyError, TypeError):
            return default

    typ = event["type"]
    obj = event["data"]["object"]

    if typ == "checkout.session.completed":
        user_id = g(obj, "client_reference_id")
        customer = g(obj, "customer")
        if user_id and customer:
            store.set_customer(user_id, customer)

    elif typ in (
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    ):
        customer = g(obj, "customer")
        user_id = store.user_by_customer(customer) if customer else None
        if user_id:
            items = g(g(obj, "items") or {}, "data") or []
            price_id = g(g(items[0], "price") or {}, "id") if items else None
            tier = _tier_for_price(cfg, price_id)
            status = g(obj, "status", "canceled")
            active = status in ("active", "trialing") and typ != "customer.subscription.deleted"
            store.set_subscription(
                user_id,
                tier=tier if (active and tier) else "free",
                status=status,
                stripe_customer_id=customer,
                period_end=g(obj, "current_period_end"),
            )

    return {"received": True}
