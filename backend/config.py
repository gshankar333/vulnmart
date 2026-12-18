"""
VulnMart configuration.

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    # [A02 / A05] Hard-coded, guessable secrets committed to source control
    SECRET_KEY = "secret123"
    JWT_SECRET = "secret123"
    JWT_ALGORITHM = "HS256"

    # [A05] Debug mode left on in "production"
    DEBUG = True

    DATABASE = os.path.join(BASE_DIR, "vulnmart.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    INVOICE_FOLDER = os.path.join(BASE_DIR, "invoices")
    LOG_FILE = os.path.join(BASE_DIR, "logs", "app.log")

    # [A02] Static admin API key (also leaked in frontend/js/config.js)
    ADMIN_API_KEY = "vm-admin-7f3c2b9e-2024"

    # [API10] Third-party shipping provider. Any authenticated user can change it.
    SHIPPING_PROVIDER_URL = "http://127.0.0.1:5000/mock/shipping-provider/quote"

    # [A05] Cloud credentials hard-coded "temporarily"
    AWS_ACCESS_KEY_ID = "AKIAVULNMARTEXAMPLE1"
    AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYVULNMARTKEY"

    HOST = os.environ.get("VULNMART_HOST", "127.0.0.1")
    PORT = int(os.environ.get("VULNMART_PORT", "5000"))
