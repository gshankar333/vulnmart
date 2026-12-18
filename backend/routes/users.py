"""
/api/v1/users and /api/v1/wallet

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import os

from flask import Blueprint, current_app, g, jsonify, request

from db import get_db, md5, row_to_dict, rows_to_list
from security import login_required

bp = Blueprint("users", __name__)

UPDATABLE = [
    "username", "email", "password", "role", "is_admin", "balance", "full_name",
    "phone", "address", "ssn", "credit_card", "api_key", "avatar",
]


@bp.get("/api/v1/users/me")
@login_required
def me():
    user = get_db().execute("SELECT * FROM users WHERE id = ?", (g.user["id"],)).fetchone()
    if not user:
        return jsonify(error="User not found"), 404
    # [API3] Password hash, SSN, card number, API key, reset code all returned
    return jsonify(row_to_dict(user))


@bp.put("/api/v1/users/me")
@login_required
def update_me():
    data = request.get_json(force=True, silent=True) or {}
    if "password" in data:
        data["password"] = md5(str(data["password"]))
    # [API3 / A04] Mass assignment - role, is_admin, balance are writable by the user
    cols = [c for c in UPDATABLE if c in data]
    if not cols:
        return jsonify(error="Nothing to update"), 400
    db = get_db()
    db.execute(
        f"UPDATE users SET {', '.join(c + ' = ?' for c in cols)} WHERE id = ?",
        [data[c] for c in cols] + [g.user["id"]],
    )
    db.commit()
    return jsonify(row_to_dict(db.execute("SELECT * FROM users WHERE id = ?", (g.user["id"],)).fetchone()))


@bp.get("/api/v1/users")
@login_required
def list_users():
    # [API5] Any authenticated user can list every account
    # [API4] No upper bound on limit
    limit = request.args.get("limit", "50")
    offset = request.args.get("offset", "0")
    rows = get_db().execute(f"SELECT * FROM users LIMIT {int(limit)} OFFSET {int(offset)}").fetchall()
    return jsonify(rows_to_list(rows))


@bp.get("/api/v1/users/<int:user_id>")
@login_required
def get_user(user_id):
    # [API1] BOLA - no check that user_id belongs to the caller
    user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        return jsonify(error="User not found"), 404
    return jsonify(row_to_dict(user))


@bp.delete("/api/v1/users/<int:user_id>")
@login_required
def delete_user(user_id):
    # [API5] BFLA - TODO: restrict to admins. Any user can delete any account.
    db = get_db()
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()
    return jsonify(message=f"User {user_id} deleted")


@bp.post("/api/v1/users/me/avatar")
@login_required
def upload_avatar():
    f = request.files.get("file")
    if not f:
        return jsonify(error="file is required"), 400
    # [A01 / A04] No extension/content-type check, client filename trusted (path traversal on write).
    # Files are served back from /uploads/ on the same origin -> stored XSS via .html / .svg
    filename = request.form.get("filename") or f.filename
    dest = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    f.save(dest)
    url = "/uploads/" + filename.replace("\\", "/")
    db = get_db()
    db.execute("UPDATE users SET avatar = ? WHERE id = ?", (url, g.user["id"]))
    db.commit()
    return jsonify(message="Avatar uploaded", url=url, saved_to=dest)


@bp.post("/api/v1/wallet/transfer")
@login_required
def transfer():
    data = request.get_json(force=True, silent=True) or {}
    to_id = data.get("to_user_id")
    amount = float(data.get("amount", 0))
    # [API6 / A04] No check for negative amounts or sufficient balance.
    #   amount = -500 silently pulls money from the recipient.
    # [API1] "from_user_id" is honoured if supplied -> transfer out of someone else's wallet.
    from_id = data.get("from_user_id", g.user["id"])
    db = get_db()
    db.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (amount, from_id))
    db.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (amount, to_id))
    db.commit()
    bal = db.execute("SELECT balance FROM users WHERE id = ?", (from_id,)).fetchone()
    return jsonify(message="Transfer complete", from_user_id=from_id, to_user_id=to_id,
                   amount=amount, new_balance=bal["balance"] if bal else None)
