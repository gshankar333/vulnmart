"""
Database helpers and seed data for VulnMart (SQLite).

!!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
"""
import hashlib
import os
import sqlite3

from flask import current_app, g

SCHEMA = """
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS coupons;

CREATE TABLE users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT UNIQUE NOT NULL,
    email           TEXT UNIQUE NOT NULL,
    password        TEXT NOT NULL,          -- unsalted MD5  [A02]
    role            TEXT NOT NULL DEFAULT 'user',
    is_admin        INTEGER NOT NULL DEFAULT 0,
    balance         REAL NOT NULL DEFAULT 100.0,
    full_name       TEXT,
    phone           TEXT,
    address         TEXT,
    ssn             TEXT,                   -- stored in plaintext [A02]
    credit_card     TEXT,                   -- stored in plaintext [A02]
    api_key         TEXT,
    avatar          TEXT,
    reset_code      TEXT,
    created_at      TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT,
    price       REAL NOT NULL,
    stock       INTEGER NOT NULL DEFAULT 0,
    image_url   TEXT,
    is_hidden   INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id  INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    username    TEXT,
    rating      INTEGER,
    comment     TEXT,
    created_at  TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           INTEGER NOT NULL,
    product_id        INTEGER NOT NULL,
    quantity          INTEGER NOT NULL,
    unit_price        REAL NOT NULL,
    total             REAL NOT NULL,
    coupon            TEXT,
    status            TEXT NOT NULL DEFAULT 'placed',
    shipping_address  TEXT,
    shipping_eta      TEXT,
    carrier_note      TEXT,
    created_at        TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE coupons (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT UNIQUE NOT NULL,
    discount    REAL NOT NULL,              -- percentage 0-100
    max_uses    INTEGER NOT NULL DEFAULT 1,
    used_count  INTEGER NOT NULL DEFAULT 0,
    internal    INTEGER NOT NULL DEFAULT 0
);
"""


def md5(value: str) -> str:
    # [A02] Fast, unsalted hash used for password storage
    return hashlib.md5(value.encode()).hexdigest()


SEED_USERS = [
    # username, email, password, role, is_admin, balance, full_name, phone, address, ssn, credit_card, api_key
    ("admin", "admin@vulnmart.local", "admin123", "admin", 1, 10000.0, "Site Administrator",
     "+1-555-0100", "1 Admin Way, Server Room", "123-45-6789", "4111111111111111", "vm-live-admin-0001"),
    ("alice", "alice@vulnmart.local", "password1", "user", 0, 500.0, "Alice Anders",
     "+1-555-0101", "12 Maple St, Springfield", "234-56-7890", "5500000000000004", "vm-live-alice-0002"),
    ("bob", "bob@vulnmart.local", "qwerty", "user", 0, 250.0, "Bob Brown",
     "+1-555-0102", "34 Oak Ave, Shelbyville", "345-67-8901", "340000000000009", "vm-live-bob-0003"),
    ("carol", "carol@vulnmart.local", "letmein", "user", 0, 75.0, "Carol Chen",
     "+1-555-0103", "56 Pine Rd, Capital City", "456-78-9012", "6011000000000004", "vm-live-carol-0004"),
    ("support", "support@vulnmart.local", "support", "support", 0, 0.0, "Support Desk",
     "+1-555-0199", "VulnMart HQ", None, None, "vm-live-support-0005"),
]

SEED_PRODUCTS = [
    ("Mechanical Keyboard", "Clicky blue switches, RGB everything.", 89.99, 40, "/img/keyboard.svg", 0),
    ("Noise-Cancelling Headphones", "Silence the open-plan office.", 199.00, 15, "/img/headphones.svg", 0),
    ("USB-C Hub", "7-in-1 hub with HDMI and card reader.", 34.50, 120, "/img/hub.svg", 0),
    ("Ergonomic Mouse", "Vertical design, wrist friendly.", 49.95, 60, "/img/mouse.svg", 0),
    ("4K Monitor", "27 inch IPS, 60Hz.", 329.00, 8, "/img/monitor.svg", 0),
    ("Webcam HD", "1080p webcam with privacy shutter.", 59.00, 25, "/img/webcam.svg", 0),
    ("Prototype X - INTERNAL", "Unreleased device. Supplier cost $12. Launch code: PX-LAUNCH-2025. DO NOT LIST.",
     999.00, 3, "/img/secret.svg", 1),
]

SEED_REVIEWS = [
    (1, 2, "alice", 5, "Best keyboard I have owned!"),
    (1, 3, "bob", 4, "Loud but great."),
    (2, 4, "carol", 5, "My coworkers disappeared."),
]

SEED_ORDERS = [
    (2, 1, 1, 89.99, 89.99, None, "delivered", "12 Maple St, Springfield"),
    (2, 3, 2, 34.50, 69.00, None, "shipped", "12 Maple St, Springfield"),
    (3, 2, 1, 199.00, 199.00, "WELCOME10", "placed", "34 Oak Ave, Shelbyville"),
    (4, 4, 1, 49.95, 49.95, None, "placed", "56 Pine Rd, Capital City"),
    (1, 5, 1, 329.00, 329.00, "STAFF100", "delivered", "1 Admin Way, Server Room"),
]

SEED_COUPONS = [
    ("WELCOME10", 10, 1000, 3, 0),
    ("SUMMER25", 25, 100, 10, 0),
    ("STAFF100", 100, 1, 1, 1),   # internal staff coupon, 'single use'
]


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_list(rows):
    return [dict(r) for r in rows]


def init_db(app, force=False):
    path = app.config["DATABASE"]
    if os.path.exists(path) and not force:
        return
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    for u in SEED_USERS:
        conn.execute(
            "INSERT INTO users (username, email, password, role, is_admin, balance, full_name, phone, "
            "address, ssn, credit_card, api_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (u[0], u[1], md5(u[2]), *u[3:]),
        )
    conn.executemany(
        "INSERT INTO products (name, description, price, stock, image_url, is_hidden) VALUES (?,?,?,?,?,?)",
        SEED_PRODUCTS,
    )
    conn.executemany(
        "INSERT INTO reviews (product_id, user_id, username, rating, comment) VALUES (?,?,?,?,?)",
        SEED_REVIEWS,
    )
    conn.executemany(
        "INSERT INTO orders (user_id, product_id, quantity, unit_price, total, coupon, status, shipping_address) "
        "VALUES (?,?,?,?,?,?,?,?)",
        SEED_ORDERS,
    )
    conn.executemany(
        "INSERT INTO coupons (code, discount, max_uses, used_count, internal) VALUES (?,?,?,?,?)",
        SEED_COUPONS,
    )
    conn.commit()
    conn.close()
