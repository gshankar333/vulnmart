"""
/api/v1/admin - back-office functions

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import csv
import io
import os
import subprocess

import yaml
from flask import Blueprint, Response, current_app, jsonify, request

from db import get_db, init_db, rows_to_list
from security import admin_key_or_admin, admin_required

bp = Blueprint("admin", __name__, url_prefix="/api/v1/admin")


@bp.get("/stats")
@admin_required
def stats():
    db = get_db()
    return jsonify(
        users=db.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
        orders=db.execute("SELECT COUNT(*) c FROM orders").fetchone()["c"],
        revenue=db.execute("SELECT COALESCE(SUM(total),0) s FROM orders").fetchone()["s"],
        products=db.execute("SELECT COUNT(*) c FROM products").fetchone()["c"],
    )


@bp.get("/users/export")
@admin_key_or_admin
def export_users():
    # [A02] Full PII + card numbers exported in clear text; static API key in the frontend grants access
    rows = rows_to_list(get_db().execute("SELECT * FROM users").fetchall())
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=users.csv"})


@bp.post("/system/ping")
@admin_required
def ping():
    host = (request.get_json(force=True, silent=True) or {}).get("host", "127.0.0.1")
    flag = "-n" if os.name == "nt" else "-c"
    # [A03] OS command injection: {"host": "127.0.0.1 && whoami"}
    result = subprocess.run(f"ping {flag} 1 {host}", shell=True, capture_output=True, text=True, timeout=30)
    return jsonify(command=f"ping {flag} 1 {host}", stdout=result.stdout, stderr=result.stderr,
                   returncode=result.returncode)


@bp.post("/config/import")
@admin_required
def import_config():
    raw = request.get_data(as_text=True)
    # [A08] Unsafe YAML deserialisation -> arbitrary object construction / code execution
    #   !!python/object/apply:os.system ["whoami"]
    cfg = yaml.load(raw, Loader=yaml.UnsafeLoader)
    if isinstance(cfg, dict):
        for k, v in cfg.items():
            current_app.config[str(k).upper()] = v
    return jsonify(message="Configuration imported", parsed=repr(cfg))


@bp.post("/db/reset")
@admin_required
def reset_db():
    init_db(current_app, force=True)
    return jsonify(message="Database reset to seed data")
