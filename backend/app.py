"""
VulnMart - a deliberately vulnerable e-commerce application.

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
Never deploy on a network you do not control. Binds to 127.0.0.1 by default.

Run:  python app.py            (then open http://127.0.0.1:5000)
Reset: python app.py --reset

The React frontend is served from ../frontend/dist (build it with `npm run build`).
During frontend development use `npm run dev` instead (Vite on :5173 proxies /api here).
"""
import logging
import os
import sys
import traceback

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from config import BASE_DIR, Config
from db import close_db, get_db, init_db
from routes import admin, auth, misc, orders, products, users

FRONTEND_DIR = os.path.abspath(
    os.environ.get("VULNMART_FRONTEND_DIST", os.path.join(BASE_DIR, "..", "frontend", "dist"))
)

NO_BUILD_HTML = """<!doctype html><title>VulnMart</title>
<h1>VulnMart API is running</h1>
<p>The React frontend has not been built yet.</p>
<ul>
  <li>Production-style: <code>cd frontend &amp;&amp; npm install &amp;&amp; npm run build</code>, then reload this page.</li>
  <li>Development: <code>cd frontend &amp;&amp; npm install &amp;&amp; npm run dev</code> and open
      <a href="http://127.0.0.1:5173">http://127.0.0.1:5173</a>.</li>
</ul>"""


def setup_logging(app):
    os.makedirs(os.path.dirname(app.config["LOG_FILE"]), exist_ok=True)
    handler = logging.FileHandler(app.config["LOG_FILE"])
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger = logging.getLogger("vulnmart")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    logger.addHandler(logging.StreamHandler(sys.stdout))


def seed_invoices(app):
    folder = app.config["INVOICE_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    with app.app_context():
        rows = get_db().execute(
            "SELECT o.id, o.total, o.shipping_address, u.full_name, u.credit_card "
            "FROM orders o JOIN users u ON u.id = o.user_id"
        ).fetchall()
        for r in rows:
            with open(os.path.join(folder, f"invoice_{r['id']}.txt"), "w") as fh:
                fh.write(
                    f"VulnMart Invoice #{r['id']}\nCustomer: {r['full_name']}\n"
                    f"Ship to: {r['shipping_address']}\nCard: {r['credit_card']}\nTotal: ${r['total']:.2f}\n"
                )


def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    app.config["SHIPPING_PROVIDER_URL"] = f"http://127.0.0.1:{Config.PORT}/mock/shipping-provider/quote"

    init_db(app, force="--reset" in sys.argv)
    setup_logging(app)
    seed_invoices(app)
    app.teardown_appcontext(close_db)

    for module in (auth, users, products, orders, admin, misc):
        app.register_blueprint(module.bp)

    @app.after_request
    def insecure_headers(resp):
        origin = request.headers.get("Origin")
        # [A05 / API8] CORS reflects any origin *with* credentials
        if origin:
            resp.headers["Access-Control-Allow-Origin"] = origin
            resp.headers["Access-Control-Allow-Credentials"] = "true"
        resp.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type, X-Admin-Key, X-Debug-Admin"
        resp.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
        # [A05] Version disclosure; no CSP, HSTS, X-Frame-Options, X-Content-Type-Options
        resp.headers["X-Powered-By"] = "VulnMart/0.9.1 (Flask; Python " + sys.version.split()[0] + ")"
        return resp

    @app.errorhandler(Exception)
    def handle_error(exc):
        if isinstance(exc, HTTPException):
            return jsonify(error=exc.name, description=exc.description), exc.code
        # [A05 / API8] Full stack trace returned to the client
        return jsonify(error=str(exc), type=type(exc).__name__, trace=traceback.format_exc()), 500

    # ---------------- static content ----------------

    def spa_index():
        if not os.path.exists(os.path.join(FRONTEND_DIR, "index.html")):
            return NO_BUILD_HTML, 200
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/")
    def index():
        return spa_index()

    @app.get("/uploads/")
    def uploads_index():
        # [A05] Directory listing of user uploads
        files = []
        for root, _dirs, names in os.walk(app.config["UPLOAD_FOLDER"]):
            for n in names:
                files.append(os.path.relpath(os.path.join(root, n), app.config["UPLOAD_FOLDER"]).replace("\\", "/"))
        return "<h1>Index of /uploads/</h1>" + "".join(f'<a href="/uploads/{f}">{f}</a><br>' for f in files)

    @app.get("/uploads/<path:name>")
    def uploads(name):
        return send_from_directory(app.config["UPLOAD_FOLDER"], name)

    @app.get("/logs/<path:name>")
    def logs(name):
        # [A05 / A09] Application log (with passwords and reset codes) publicly downloadable
        return send_from_directory(os.path.dirname(app.config["LOG_FILE"]), name, mimetype="text/plain")

    @app.get("/<path:path>")
    def frontend(path):
        # Unknown API paths stay JSON 404s; everything else is the React single-page app.
        if path.startswith("api/"):
            return jsonify(error="Not Found"), 404
        if os.path.isfile(os.path.join(FRONTEND_DIR, path)):
            return send_from_directory(FRONTEND_DIR, path)
        return spa_index()  # client-side routes: /login, /products/1, /orders/3, /admin ...

    return app


app = create_app()

if __name__ == "__main__":
    print("\n  VulnMart is INTENTIONALLY VULNERABLE. Do not expose it to untrusted networks.")
    print(f"  Listening on http://{Config.HOST}:{Config.PORT}\n")
    # [A05] Werkzeug debugger enabled (interactive console on errors when not caught)
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG, threaded=True)
