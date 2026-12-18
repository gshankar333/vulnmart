"""
Home-grown JWT + auth decorators.

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import base64
import hashlib
import hmac
import json
import logging
import time
from functools import wraps

from flask import current_app, g, jsonify, request

log = logging.getLogger("vulnmart")


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def jwt_encode(payload: dict) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    # [API2] No "exp" claim is ever set -> tokens live forever
    payload = dict(payload, iat=int(time.time()))
    signing_input = _b64url(json.dumps(header).encode()) + "." + _b64url(json.dumps(payload).encode())
    sig = hmac.new(current_app.config["JWT_SECRET"].encode(), signing_input.encode(), hashlib.sha256).digest()
    return signing_input + "." + _b64url(sig)


def jwt_decode(token: str) -> dict:
    parts = token.split(".")
    if len(parts) < 2:
        raise ValueError("Malformed token")
    header = json.loads(_b64url_decode(parts[0]))
    payload = json.loads(_b64url_decode(parts[1]))
    signature = parts[2] if len(parts) > 2 else ""

    alg = str(header.get("alg", "")).lower()
    # [API2 / A07] "none" algorithm accepted -> unsigned tokens are trusted
    if alg == "none":
        return payload

    signing_input = parts[0] + "." + parts[1]
    expected = hmac.new(current_app.config["JWT_SECRET"].encode(), signing_input.encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64url(expected), signature):
        raise ValueError("Invalid signature")
    # [API2] "exp" is never validated
    return payload


def get_token():
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    # [API2] Tokens accepted from query string (leak via logs, Referer, history)
    return request.args.get("token") or request.cookies.get("token")


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = get_token()
        if not token:
            return jsonify(error="Authentication required"), 401
        try:
            g.user = jwt_decode(token)
        except Exception as exc:  # noqa: BLE001
            # [A05] Verbose error leaks verification details
            return jsonify(error="Invalid token", detail=str(exc)), 401
        return fn(*args, **kwargs)

    return wrapper


def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapper(*args, **kwargs):
        # [A01 / API5] Role is trusted straight from the (forgeable) token, never re-checked in DB.
        # [A01] A debug header also grants admin.
        if g.user.get("role") == "admin" or request.headers.get("X-Debug-Admin") == "true":
            return fn(*args, **kwargs)
        # [A09] Authorization failures are not logged
        return jsonify(error="Admin only"), 403

    return wrapper


def admin_key_or_admin(fn):
    """Accepts either an admin JWT or the static admin API key."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        key = request.headers.get("X-Admin-Key") or request.args.get("admin_key")
        if key and key == current_app.config["ADMIN_API_KEY"]:
            g.user = {"id": 0, "username": "api-key", "role": "admin"}
            return fn(*args, **kwargs)
        return admin_required(fn)(*args, **kwargs)

    return wrapper
