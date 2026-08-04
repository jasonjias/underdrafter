"""Bearer-token auth for the API.

The web app (Auth.js on Vercel) authenticates users with Google, then mints
short-lived HS256 JWTs signed with API_JWT_SECRET (an env var shared between
the web deployment and this API). This module verifies them — the API never
talks to Google or handles the OAuth flow itself.

Env-gated: with no API_JWT_SECRET set (local dev, tests), every request runs
as a local dev user and no token is required — the app behaves exactly as
before auth existed.
"""
import os

import jwt
from fastapi import HTTPException, Request

ALG = "HS256"
DEV_USER = {"sub": "dev-local", "email": "dev@localhost", "name": "Dev User"}


def _secret() -> str | None:
    return os.environ.get("API_JWT_SECRET", "").strip() or None


def require_user(request: Request) -> dict:
    """FastAPI dependency: returns verified token claims (sub/email/name)."""
    secret = _secret()
    if not secret:
        return dict(DEV_USER)
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(401, "missing bearer token")
    token = header.split(" ", 1)[1].strip()
    try:
        claims = jwt.decode(
            token, secret, algorithms=[ALG],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as e:
        raise HTTPException(401, f"invalid token: {e}")
    return claims
