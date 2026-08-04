"""Tier limits — metered on templates, never on pages. Enforced server-side
only; the frontend is never trusted with a limit decision."""

LIMITS = {
    "free": {"templates": 1, "fills_per_month": 25},
    "solo": {"templates": 10, "fills_per_month": 1000},
    "pro": {"templates": None, "fills_per_month": None},  # None = unlimited
}


def limits_for(tier: str) -> dict:
    return LIMITS.get(tier, LIMITS["free"])
