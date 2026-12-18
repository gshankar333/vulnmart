"""
Miscellaneous web-app features: invoices, greeting cards, cart cookie, debug.
Plus legacy (/api/v0) and internal (/api/internal) endpoints that are NOT in the API contract.

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import base64
import os
import pickle
import platform
import sys

from flask import Blueprint, Response, current_app, g, jsonify, make_response, render_template_string, request

from db import get_db, md5, rows_to_list
from security import login_required

bp = Blueprint("misc", __name__)


# ---------------------------------------------------------------------------
# Invoices - path traversal  [A01]
# ---------------------------------------------------------------------------

@bp.get("/api/v1/invoices/download")
@login_required
def download_invoice():
    name = request.args.get("file", "")
    # [A01] Path traversal: ?file=../config.py  or  ?file=../../../../Windows/win.ini
    # [API1] No check that the invoice belongs to the caller: invoice_1.txt, invoice_2.txt, ...
    path = os.path.join(current_app.config["INVOICE_FOLDER"], name)
    with open(path, "rb") as fh:
        data = fh.read()
    return Response(data, mimetype="text/plain")


# ---------------------------------------------------------------------------
# Greeting cards - server-side template injection  [A03]
# ---------------------------------------------------------------------------

@bp.post("/api/v1/greeting-card")
@login_required
def greeting_card():
    data = request.get_json(force=True, silent=True) or {}
    name = data.get("recipient", "friend")
    message = data.get("message", "Enjoy your gift!")
    # [A03] SSTI: user input concatenated into a Jinja2 template.  {{ 7*7 }}  /  {{ config }}
    template = (
        "<div class='card'><h2>Dear " + name + ",</h2>"
        "<p>" + message + "</p><small>Sent with love via VulnMart</small></div>"
    )
    return jsonify(html=render_template_string(template))


# ---------------------------------------------------------------------------
# Cart stored in a pickled cookie  [A08]
# ---------------------------------------------------------------------------

@bp.get("/api/v1/cart")
def get_cart():
    raw = request.cookies.get("cart")
    if not raw:
        return jsonify(items=[])
    # [A08] Insecure deserialisation of attacker-controlled data -> RCE
    cart = pickle.loads(base64.b64decode(raw))
    return jsonify(items=cart)


@bp.post("/api/v1/cart")
def save_cart():
    items = (request.get_json(force=True, silent=True) or {}).get("items", [])
    resp = make_response(jsonify(items=items))
    # [A05] Cookie without HttpOnly / Secure / SameSite, not signed
    resp.set_cookie("cart", base64.b64encode(pickle.dumps(items)).decode())
    return resp


# ---------------------------------------------------------------------------
# Debug / internal  [A05 / API8 / API9]
# ---------------------------------------------------------------------------

@bp.get("/api/v1/debug/config")
def debug_config():
    # [A05 / API8] Leaks every secret in the app config, unauthenticated
    cfg = {k: (v if isinstance(v, (str, int, float, bool, type(None))) else str(v))
           for k, v in current_app.config.items()}
    return jsonify(config=cfg, env=dict(os.environ) if request.args.get("env") else "add ?env=1")


@bp.get("/api/internal/health")
def internal_health():
    # [API9] Undocumented internal endpoint, no auth
    return jsonify(
        status="ok",
        python=sys.version,
        platform=platform.platform(),
        cwd=os.getcwd(),
        database=current_app.config["DATABASE"],
        jwt_secret=current_app.config["JWT_SECRET"],
        admin_api_key=current_app.config["ADMIN_API_KEY"],
    )


# ---------------------------------------------------------------------------
# Legacy API v0 - deprecated but still deployed  [API9 / API2]
# ---------------------------------------------------------------------------

@bp.get("/api/v0/users")
def v0_users():
    # [API9] Old version without authentication; returns hashes, SSNs, cards
    return jsonify(rows_to_list(get_db().execute("SELECT * FROM users").fetchall()))


@bp.get("/api/v0/users/search")
def v0_user_search():
    q = request.args.get("q", "")
    # [A03] SQL injection in legacy search
    rows = get_db().execute(f"SELECT id, username, email FROM users WHERE username LIKE '%{q}%'").fetchall()
    return jsonify(rows_to_list(rows))


@bp.post("/api/v0/users/<int:user_id>/password")
def v0_set_password(user_id):
    # [API9 / API2] Legacy password reset - no authentication, no token, no old password
    new_password = (request.get_json(force=True, silent=True) or {}).get("password", "")
    db = get_db()
    db.execute("UPDATE users SET password = ? WHERE id = ?", (md5(new_password), user_id))
    db.commit()
    return jsonify(message=f"Password for user {user_id} changed")


@bp.get("/api/v0/orders/<int:order_id>")
def v0_order(order_id):
    row = get_db().execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    return jsonify(dict(row) if row else {})


# ---------------------------------------------------------------------------
# Open redirect  [A01]
# ---------------------------------------------------------------------------

@bp.get("/redirect")
def open_redirect():
    target = request.args.get("url", "/")
    # [A01] Unvalidated redirect
    resp = make_response("", 302)
    resp.headers["Location"] = target
    return resp
