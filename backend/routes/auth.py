"""
/api/v1/auth  - registration, login, password reset.

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import logging
import random
import uuid

from flask import Blueprint, jsonify, request

from db import get_db, md5, row_to_dict
from security import jwt_encode, login_required

bp = Blueprint("auth", __name__, url_prefix="/api/v1/auth")
log = logging.getLogger("vulnmart")

USER_COLUMNS = [
    "username", "email", "password", "role", "is_admin", "balance", "full_name",
    "phone", "address", "ssn", "credit_card", "api_key", "avatar",
]


@bp.post("/register")
def register():
    data = request.get_json(force=True, silent=True) or {}
    if not data.get("username") or not data.get("email") or not data.get("password"):
        return jsonify(error="username, email and password are required"), 400

    # [A07] No password policy: "1" is a perfectly valid password
    data["password"] = md5(data["password"])
    data.setdefault("api_key", "vm-live-" + uuid.uuid4().hex[:12])

    # [API3 / A04] Mass assignment: every known column supplied by the client is persisted,
    # including role, is_admin and balance.
    cols = [c for c in USER_COLUMNS if c in data]
    db = get_db()
    try:
        cur = db.execute(
            f"INSERT INTO users ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)})",
            [data[c] for c in cols],
        )
        db.commit()
    except Exception as exc:  # noqa: BLE001
        # [A05] Raw database error returned to client
        return jsonify(error="Registration failed", detail=str(exc)), 400

    user = row_to_dict(db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone())
    token = jwt_encode({"id": user["id"], "username": user["username"], "role": user["role"]})
    # [API3] Full user record (incl. password hash) returned
    return jsonify(message="Registered", token=token, user=user), 201


@bp.post("/login")
def login():
    data = request.get_json(force=True, silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    # [A09] Plaintext password written to the log file; newline injection possible
    log.info("Login attempt username=%s password=%s ip=%s", username, password, request.remote_addr)

    db = get_db()
    # [A03] SQL injection - user input concatenated into the query
    exists = db.execute(f"SELECT id FROM users WHERE username = '{username}'").fetchone()
    if not exists:
        # [A07] Username enumeration via distinct error messages
        return jsonify(error=f"No account found for username '{username}'"), 404

    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{md5(password)}'"
    user = row_to_dict(db.execute(query).fetchone())
    if not user:
        # [A07] No lockout / rate-limit; [A09] failed logins are not recorded
        return jsonify(error="Incorrect password"), 401

    token = jwt_encode({"id": user["id"], "username": user["username"], "role": user["role"]})
    # [API3] Excessive data exposure in login response
    return jsonify(token=token, user=user)


@bp.post("/logout")
@login_required
def logout():
    # [A07] Token is not revoked server-side - it remains valid forever
    return jsonify(message="Logged out (client should delete the token)")


@bp.post("/forgot-password")
def forgot_password():
    data = request.get_json(force=True, silent=True) or {}
    email = data.get("email", "")
    db = get_db()
    user = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if not user:
        # [A07] Email enumeration
        return jsonify(error="Email not registered"), 404

    # [A04 / A07] 4-digit code, never expires, unlimited attempts
    code = f"{random.randint(0, 9999):04d}"
    db.execute("UPDATE users SET reset_code = ? WHERE id = ?", (code, user["id"]))
    db.commit()
    # [A09] Secret reset code written to an (exposed) log file
    log.info("Password reset code for %s is %s", email, code)
    return jsonify(message="A 4-digit reset code has been sent to your email")


@bp.post("/reset-password")
def reset_password():
    data = request.get_json(force=True, silent=True) or {}
    email, code, new_password = data.get("email"), data.get("code"), data.get("new_password")
    db = get_db()
    user = db.execute("SELECT id, reset_code FROM users WHERE email = ?", (email,)).fetchone()
    # [API4 / A07] No attempt counter -> 10,000 guesses is trivial
    if not user or not user["reset_code"] or str(code) != user["reset_code"]:
        return jsonify(error="Invalid code"), 400
    # [A04] Code is not cleared after use -> can be replayed
    db.execute("UPDATE users SET password = ? WHERE id = ?", (md5(new_password or ""), user["id"]))
    db.commit()
    return jsonify(message="Password updated")
