"""
/api/v1/products and reviews

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import base64
import urllib.request

from flask import Blueprint, g, jsonify, request

from db import get_db, row_to_dict, rows_to_list
from security import admin_required, login_required

bp = Blueprint("products", __name__, url_prefix="/api/v1/products")


@bp.get("")
def list_products():
    search = request.args.get("search", "")
    sort = request.args.get("sort", "id")
    limit = request.args.get("limit", "20")
    # [A03] SQL injection in search, sort (ORDER BY) and limit.
    #   e.g. ?search=' OR 1=1--   reveals hidden products
    #   e.g. ?search=' UNION SELECT id,username,password,email,balance,role,is_admin FROM users--
    query = (
        "SELECT id, name, description, price, stock, image_url, is_hidden FROM products "
        f"WHERE is_hidden = 0 AND name LIKE '%{search}%' ORDER BY {sort} LIMIT {limit}"
    )
    rows = get_db().execute(query).fetchall()
    return jsonify(products=rows_to_list(rows), query=query)  # [A05] query echoed back


@bp.get("/<int:product_id>")
def get_product(product_id):
    db = get_db()
    # [A01] Hidden products are returned if you know/guess the id
    product = row_to_dict(db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone())
    if not product:
        return jsonify(error="Product not found"), 404
    product["reviews"] = rows_to_list(
        db.execute("SELECT * FROM reviews WHERE product_id = ? ORDER BY id DESC", (product_id,)).fetchall()
    )
    return jsonify(product)


@bp.post("/<int:product_id>/reviews")
@login_required
def add_review(product_id):
    data = request.get_json(force=True, silent=True) or {}
    # [A03] Comment stored unsanitised and later rendered with innerHTML -> stored XSS
    # [API1 / API3] user_id / username can be overridden by the client -> review impersonation
    user_id = data.get("user_id", g.user["id"])
    username = data.get("username", g.user.get("username"))
    db = get_db()
    cur = db.execute(
        "INSERT INTO reviews (product_id, user_id, username, rating, comment) VALUES (?,?,?,?,?)",
        (product_id, user_id, username, data.get("rating", 5), data.get("comment", "")),
    )
    db.commit()
    return jsonify(id=cur.lastrowid, message="Review added"), 201


@bp.delete("/reviews/<int:review_id>")
@login_required
def delete_review(review_id):
    # [API1] Anyone can delete anyone's review
    db = get_db()
    db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    db.commit()
    return jsonify(message="Review deleted")


@bp.post("")
@admin_required
def create_product():
    data = request.get_json(force=True, silent=True) or {}
    db = get_db()
    cur = db.execute(
        "INSERT INTO products (name, description, price, stock, image_url, is_hidden) VALUES (?,?,?,?,?,?)",
        (data.get("name"), data.get("description"), data.get("price", 0), data.get("stock", 0),
         data.get("image_url"), data.get("is_hidden", 0)),
    )
    db.commit()
    return jsonify(id=cur.lastrowid, message="Product created"), 201


@bp.put("/<int:product_id>")
@login_required
def update_product(product_id):
    # [API5] BFLA - only login is checked; any user can change prices/stock
    data = request.get_json(force=True, silent=True) or {}
    allowed = ["name", "description", "price", "stock", "image_url", "is_hidden"]
    cols = [c for c in allowed if c in data]
    if not cols:
        return jsonify(error="Nothing to update"), 400
    db = get_db()
    db.execute(f"UPDATE products SET {', '.join(c + ' = ?' for c in cols)} WHERE id = ?",
               [data[c] for c in cols] + [product_id])
    db.commit()
    return jsonify(row_to_dict(db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()))


@bp.post("/import-image")
@login_required
def import_image():
    data = request.get_json(force=True, silent=True) or {}
    url = data.get("url", "")
    # [A10 / API7] SSRF - any scheme/host is fetched server-side, incl. file:// and internal services.
    #   e.g. {"url": "file:///etc/passwd"}  or  {"url": "http://127.0.0.1:5000/api/internal/health"}
    with urllib.request.urlopen(url) as resp:  # no allow-list, no timeout
        body = resp.read(1024 * 1024)
        ctype = resp.headers.get("Content-Type", "application/octet-stream")
    preview = body[:4000].decode("utf-8", errors="replace")
    return jsonify(
        url=url,
        content_type=ctype,
        size=len(body),
        preview=preview,  # response body reflected back to the caller
        data_uri=f"data:{ctype};base64,{base64.b64encode(body).decode()}",
    )
