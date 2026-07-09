# Urbanship Connector (Python)

A FastAPI + SQLite backend for the Urbanship mobile app — a from-scratch
Python rewrite of the original Node/Express/MySQL connector in `../connection`,
with the exact same REST API contract (so `mobile-app/src/lib/api.ts`
didn't need any changes) and the exact same Amazon Shipping API v2
integration, ported line-for-line.

Uses **SQLite** instead of MySQL — no separate database server, no
password, no setup. It's just a file (`urbanship.db`) created automatically
the first time you run it.

## Running it

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env
# edit .env — at minimum, set JWT_SECRET (see the comment in .env.example
# for how to generate one)
python -m app.main
```

Health check: `GET http://localhost:8000/health` → `{"ok":true}`

The server runs with auto-reload enabled, so editing any file under `app/`
restarts it automatically.

## Connecting the mobile app to it

In `../mobile-app/.env`:
```
EXPO_PUBLIC_API_URL=http://localhost:8000
```
(If testing on a physical phone rather than a browser/simulator on the same
machine, use your computer's LAN IP instead of `localhost`, e.g.
`http://192.168.1.23:8000` — the phone can't resolve "localhost" as your PC.)

## What works right now, with zero extra setup

Since there's no MySQL/Amazon credentials to configure, these work
immediately after step above:
- Register / log in (real accounts, real bcrypt+JWT, stored in `urbanship.db`)
- Every screen shows real (empty, until you add data) results instead of
  "not connected" — the app is now actually talking to a live backend

## What still needs real credentials (see `.env.example`)

- **Amazon Shipping API** (`AMAZON_LWA_CLIENT_ID`, etc.) — needed for live
  carrier rates and actually purchasing/booking a shipment label. Without
  it, quotes still return your own rate-card price (once you add rows to
  `rate_cards`), and booking will return a clear error instead of a fake
  success.
- **Rate cards / warehouses / carriers data** — these tables start empty.
  Insert rows directly via a SQLite browser (e.g. "DB Browser for SQLite",
  free) pointed at `urbanship.db`, or add a small seed script if you want
  one.

## Project layout

```
app/
  main.py            FastAPI app, CORS, error-shape translation, route mounting
  config.py           loads all settings from .env
  db.py               SQLite connection + schema initialization
  adapters.py         ALL SQL queries live here (mirrors existingSystem.js)
  security.py         JWT signing/verification, password hashing
  amazon.py           Amazon Shipping API v2 client (ported from Node's amazon/client.js)
  tracking_sync.py    background job polling Amazon for tracking updates
  routes/
    auth.py            /auth/register, /auth/login
    shipments.py        /shipments (list/detail/quote/book), /shipments/:id/tracking
    notifications.py    /notifications
    warehouses.py        /warehouses
    carriers.py          /carriers
    analytics.py         /analytics
schema.sql            SQLite table definitions
```

## Relationship to `../connection` (the Node version)

Both exist side by side. This one is now the one actively used by
`mobile-app`. The Node/MySQL version in `../connection` is left as-is in
case you ever want to migrate to a "real" client-server database later —
its Amazon integration code was the source this was ported from.
