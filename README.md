# VulnMart 🛒 — a deliberately vulnerable web shop

VulnMart is a small e-commerce app (Flask REST API + React single-page frontend, SQLite) built **on purpose** to contain:

- the **OWASP Top 10 (2021)** in the main web application, and
- the **OWASP API Security Top 10 (2023)** in its REST API.

Use it for security training, CTF-style labs, testing DAST/SAST/SCA tools, and practising secure code review.

> ## ⚠ Warning
> This code is intentionally insecure and includes remote code execution, SQL injection and file-read bugs.
> Run it **only on your own machine or an isolated lab network**. It binds to `127.0.0.1` by default — do not change that on a shared network, never deploy it to the internet, and never reuse any of its code in real software.

---

## Architecture

```
 Browser ──► React SPA (Vite, React Router, axios)
                │   src/api/*  ──  every call goes through one axios client
                ▼
            Flask backend  ──  /api/v1/*  (JSON, JWT bearer auth)  ──► SQLite
                │            ──  /api/v0/*, /api/internal/*  (undocumented)
                └── serves frontend/dist in "production" mode, with SPA fallback
```

| Mode | URL | How it is wired |
|---|---|---|
| **Integrated** (one process) | http://127.0.0.1:5000 | Flask serves the built React app from `frontend/dist`; any non-API path falls back to `index.html` |
| **Development** (hot reload) | http://127.0.0.1:5173 | Vite dev server; `/api`, `/uploads`, `/logs`, `/mock`, `/redirect` are proxied to Flask on :5000 (`vite.config.js`) |

Both modes are same-origin from the browser's point of view, so cookies, `localStorage` and the XSS/CSRF labs behave identically.

## Project layout

```
vulnmart/
├── backend/                     Flask API (Python 3.10+)
│   ├── app.py                   App factory, SPA hosting, CORS/error handling
│   ├── config.py                Hard-coded secrets & settings
│   ├── db.py                    SQLite schema + seed data
│   ├── security.py              Home-grown JWT + auth decorators
│   ├── requirements.txt         Pinned, outdated dependencies (A06)
│   └── routes/
│       ├── auth.py              /api/v1/auth/*
│       ├── users.py             /api/v1/users/*, /api/v1/wallet/*
│       ├── products.py          /api/v1/products/*
│       ├── orders.py            /api/v1/orders/*, coupons, shipping integration
│       ├── admin.py             /api/v1/admin/*
│       └── misc.py              invoices, greeting cards, cart, debug, legacy v0, internal
├── frontend/                    React 18 + Vite single-page app
│   ├── .env                     VITE_* settings (incl. a leaked admin key - A02)
│   ├── index.html               Vite entry (+ CDN script without SRI - A08)
│   ├── package.json             React, React Router, outdated axios/lodash (A06)
│   ├── vite.config.js           Dev proxy to Flask, source maps in prod build (A05)
│   ├── public/img/              Product images
│   └── src/
│       ├── main.jsx             Bootstraps router, auth provider, prefs
│       ├── App.jsx              Route table
│       ├── config.js            Reads VITE_* env vars
│       ├── styles.css
│       ├── api/
│       │   ├── client.js        axios instance: base URL, bearer token, error mapping
│       │   └── index.js         authApi, usersApi, productsApi, ordersApi, adminApi, ...
│       ├── context/
│       │   └── AuthContext.jsx  Session state, login/logout/refresh, isAdmin
│       ├── components/          Navbar, Flash, ErrorBox, ProductCard, RouteGuards
│       ├── pages/               Home, ProductDetail, Login, Register, ForgotPassword,
│       │                        Profile, Orders, OrderDetail, Admin, NotFound
│       └── utils/               storage.js (localStorage session), prefs.js (lodash merge)
└── docs/
    ├── API_CONTRACT.md          Human-readable API contract (v1)
    ├── openapi.yaml             OpenAPI 3.0.3 spec (import into Postman / Burp / ZAP)
    └── VULNERABILITIES.md       Answer key: every vuln, its location and a PoC
```

### Frontend routes

| Route | Page | API calls |
|---|---|---|
| `/` | Home (search, sort) | `GET /products` |
| `/products/:id` | ProductDetail | `GET /products/{id}`, `POST /orders`, `POST /products/{id}/reviews` |
| `/login` | Login (`?next=` redirect) | `POST /auth/login` |
| `/register` | Register | `POST /auth/register` |
| `/forgot-password` | ForgotPassword | `POST /auth/forgot-password`, `POST /auth/reset-password` |
| `/profile` | Profile | `GET/PUT /users/me`, `POST /users/me/avatar`, `POST /wallet/transfer`, `POST /greeting-card` |
| `/orders` | Orders | `GET /orders` |
| `/orders/:id` | OrderDetail | `GET /orders/{id}`, `POST /orders/{id}/refund`, `POST /orders/{id}/shipping-quote`, `GET /invoices/download` |
| `/admin` | Admin | `/admin/*`, `GET/DELETE /users`, `POST /products/import-image`, `/integrations/shipping` |

## Run it

Requires **Python 3.10+** and **Node.js 18+**.

### 1. Backend

**Windows (PowerShell)**

```powershell
cd vulnmart\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

**macOS / Linux**

```bash
cd vulnmart/backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The API is now on `http://127.0.0.1:5000/api/v1`.

### 2. Frontend — pick one

**Integrated (build once, Flask serves it):**

```bash
cd vulnmart/frontend
npm install
npm run build
```

Open **http://127.0.0.1:5000**.

**Development (hot reload), with the backend still running:**

```bash
cd vulnmart/frontend
npm install
npm run dev
```

Open **http://127.0.0.1:5173**.

### Options

- Reset all data: stop the server and run `python app.py --reset` (or delete `backend/vulnmart.db`).
- Backend port: `VULNMART_PORT` (e.g. `$env:VULNMART_PORT=8080`). If you change it, also start Vite with `VULNMART_BACKEND=http://127.0.0.1:8080`.
- Serve a different build folder: `VULNMART_FRONTEND_DIST`.

Runtime files (`vulnmart.db`, `logs/`, `uploads/`, `invoices/`) are created in `backend/` on first start.

## Seed accounts

| Username | Password | Role |
|---|---|---|
| `admin` | `admin123` | admin |
| `alice` | `password1` | user |
| `bob` | `qwerty` | user |
| `carol` | `letmein` | user |
| `support` | `support` | support |

Coupons: `WELCOME10`, `SUMMER25`, `STAFF100` (internal).

## Features (attack surface)

| Area | Feature |
|---|---|
| Shop | Product search & sort, product pages, reviews |
| Account | Register, login, logout, forgot/reset password (4-digit code), profile edit, avatar upload |
| Wallet | Balance, peer-to-peer transfer |
| Orders | Checkout with coupons, order history, order details, refunds, invoice download, carrier shipping quote |
| Extras | Gift greeting-card renderer, cookie-based cart |
| Admin | Stats, user list/delete, CSV export, ping diagnostics, image import from URL, YAML config import, carrier integration |

## Vulnerability coverage

| OWASP Top 10 2021 (web app) | OWASP API Security Top 10 2023 |
|---|---|
| A01 Broken Access Control | API1 Broken Object Level Authorization |
| A02 Cryptographic Failures | API2 Broken Authentication |
| A03 Injection (SQLi, XSS, CMDi, SSTI) | API3 Broken Object Property Level Authorization |
| A04 Insecure Design | API4 Unrestricted Resource Consumption |
| A05 Security Misconfiguration | API5 Broken Function Level Authorization |
| A06 Vulnerable & Outdated Components | API6 Unrestricted Access to Sensitive Business Flows |
| A07 Identification & Authentication Failures | API7 Server Side Request Forgery |
| A08 Software & Data Integrity Failures | API8 Security Misconfiguration |
| A09 Security Logging & Monitoring Failures | API9 Improper Inventory Management |
| A10 Server-Side Request Forgery | API10 Unsafe Consumption of APIs |

Details, file locations and proofs of concept: [`docs/VULNERABILITIES.md`](docs/VULNERABILITIES.md).
Each vulnerable line is tagged in source with a comment such as `# [A03]` or `// [API1]` — strip them with a script if you want a "blind" code-review exercise.

## Suggested exercises

1. **Black-box:** import `docs/openapi.yaml` into Burp Suite, OWASP ZAP or Postman and test every endpoint against the contract. Anything the API does that the contract forbids is a finding.
2. **Recon:** find the three undocumented API surfaces (hint: read the built JavaScript bundle and its source map).
3. **SAST:** `semgrep --config p/owasp-top-ten --config p/react backend/ frontend/src/` or `bandit -r backend/`.
4. **SCA:** `pip-audit -r backend/requirements.txt`, `cd frontend && npm audit`.
5. **Fix it:** patch each issue so the implementation matches `API_CONTRACT.md`, then re-run your tests.

## License / disclaimer

Provided for education only, without warranty. You are responsible for running it safely and only testing systems you are authorised to test, and the whole code base is generated using AI.
