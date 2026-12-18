"""
/api/v1/orders, coupons, shipping integration

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import json
import urllib.request

from flask import Blueprint, current_app, g, jsonify, request

from db import get_db, row_to_dict, rows_to_list
from security import login_required

bp = Blueprint("orders", __name__)


@bp.post("/api/v1/orders")
@login_required
def create_order():
    data = request.get_json(force=True, silent=True) or {}
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (data.get("product_id"),)).fetchone()
    if not product:
        return jsonify(error="Product not found"), 404

    # [API6 / A04] Negative or zero quantity accepted -> negative total credits the wallet
    quantity = int(data.get("quantity", 1))
    # [API3 / A04] Client-supplied price is trusted when present
    unit_price = float(data.get("unit_price", product["price"]))
    total = round(unit_price * quantity, 2)

    coupon_code = data.get("coupon")
    if coupon_code:
        coupon = db.execute("SELECT * FROM coupons WHERE code = ?", (coupon_code,)).fetchone()
        if coupon:
            # [API6 / A04] max_uses is never enforced and there is no per-user tracking;
            # internal staff coupons work for everyone.
            total = round(total * (1 - coupon["discount"] / 100.0), 2)
            db.execute("UPDATE coupons SET used_count = used_count + 1 WHERE id = ?", (coupon["id"],))

    # [API6] Stock is never checked or decremented; balance can go negative
    db.execute("UPDATE users SET balance = balance - ? WHERE id = ?", (total, g.user["id"]))
    cur = db.execute(
        "INSERT INTO orders (user_id, product_id, quantity, unit_price, total, coupon, shipping_address) "
        "VALUES (?,?,?,?,?,?,?)",
        (g.user["id"], product["id"], quantity, unit_price, total, coupon_code, data.get("shipping_address")),
    )
    db.commit()
    order = row_to_dict(db.execute("SELECT * FROM orders WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify(order), 201


@bp.get("/api/v1/orders")
@login_required
def my_orders():
    # [A03] user_id filter can be overridden by query param and is concatenated into SQL
    user_id = request.args.get("user_id", g.user["id"])
    rows = get_db().execute(
        "SELECT o.*, p.name AS product_name FROM orders o JOIN products p ON p.id = o.product_id "
        f"WHERE o.user_id = {user_id} ORDER BY o.id DESC"
    ).fetchall()
    return jsonify(rows_to_list(rows))


@bp.get("/api/v1/orders/<int:order_id>")
@login_required
def get_order(order_id):
    # [API1] BOLA - any authenticated user can read any order (incl. address of other customers)
    order = get_db().execute(
        "SELECT o.*, p.name AS product_name, u.username, u.email, u.phone FROM orders o "
        "JOIN products p ON p.id = o.product_id JOIN users u ON u.id = o.user_id WHERE o.id = ?",
        (order_id,),
    ).fetchone()
    if not order:
        return jsonify(error="Order not found"), 404
    return jsonify(row_to_dict(order))


@bp.post("/api/v1/orders/<int:order_id>/refund")
@login_required
def refund(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        return jsonify(error="Order not found"), 404
    # [API1] No ownership check  [API6] No state check -> the same order can be refunded repeatedly,
    # and the refund is credited to the *caller*, not the buyer.
    db.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (order["total"], g.user["id"]))
    db.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (order_id,))
    db.commit()
    return jsonify(message="Refund issued", amount=order["total"])


@bp.get("/api/v1/coupons")
def list_coupons():
    # [API3 / API9] Unauthenticated listing exposes internal staff coupons
    return jsonify(rows_to_list(get_db().execute("SELECT * FROM coupons").fetchall()))


# ---------------------------------------------------------------------------
# Shipping integration  [API10 - Unsafe consumption of APIs]
# ---------------------------------------------------------------------------

@bp.get("/api/v1/integrations/shipping")
@login_required
def get_shipping_integration():
    return jsonify(provider_url=current_app.config["SHIPPING_PROVIDER_URL"])


@bp.put("/api/v1/integrations/shipping")
@login_required
def set_shipping_integration():
    # [API5] Any user can repoint the third-party integration (should be admin-only)
    data = request.get_json(force=True, silent=True) or {}
    current_app.config["SHIPPING_PROVIDER_URL"] = data.get("provider_url", current_app.config["SHIPPING_PROVIDER_URL"])
    return jsonify(provider_url=current_app.config["SHIPPING_PROVIDER_URL"])


@bp.post("/api/v1/orders/<int:order_id>/shipping-quote")
@login_required
def shipping_quote(order_id):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()  # [API1] no owner check
    if not order:
        return jsonify(error="Order not found"), 404

    url = current_app.config["SHIPPING_PROVIDER_URL"]
    payload = json.dumps({"order_id": order_id, "address": order["shipping_address"]}).encode()
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    # [API10] Plain HTTP, redirects followed, no timeout, no TLS, no size limit
    with urllib.request.urlopen(req) as resp:
        quote = json.loads(resp.read())

    # [API10] Third-party data trusted blindly:
    #   - eta is concatenated into SQL (second-order SQL injection)
    #   - carrier_note is stored and rendered as HTML on the order page (XSS)
    #   - 'status' from the provider overwrites our order state
    eta = quote.get("eta", "unknown")
    db.executescript(
        f"UPDATE orders SET shipping_eta = '{eta}', status = '{quote.get('status', order['status'])}' "
        f"WHERE id = {order_id};"
    )
    db.execute("UPDATE orders SET carrier_note = ? WHERE id = ?", (quote.get("carrier_note", ""), order_id))
    db.commit()
    return jsonify(order_id=order_id, provider=url, quote=quote)


@bp.post("/mock/shipping-provider/quote")
def mock_provider():
    """Stand-in for the third-party carrier API."""
    data = request.get_json(force=True, silent=True) or {}
    return jsonify(
        carrier="FastShip",
        cost=7.99,
        eta="3-5 business days",
        status="processing",
        carrier_note=f"<b>FastShip</b> will deliver order #{data.get('order_id')}",
    )
