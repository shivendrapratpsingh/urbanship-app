-- SQLite schema — same shape as connection/schema.assumed.sql (the Node/MySQL
-- version), ported to SQLite so this backend needs no separate DB server.

CREATE TABLE IF NOT EXISTS rate_cards (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  origin_country TEXT NOT NULL,
  destination_country TEXT NOT NULL,
  min_weight_kg REAL NOT NULL,
  max_weight_kg REAL NOT NULL,
  price_amount REAL NOT NULL,
  currency_code TEXT NOT NULL DEFAULT 'INR',
  transit_days INTEGER NOT NULL,
  service_name TEXT NOT NULL DEFAULT 'Standard Export'
);

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  company_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS shipments (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER,
  package_client_reference_id TEXT NOT NULL UNIQUE,
  amazon_order_id TEXT,
  amazon_shipment_id TEXT,
  amazon_tracking_id TEXT,
  origin_country TEXT NOT NULL,
  destination_country TEXT NOT NULL,
  carrier TEXT,
  weight_kg REAL NOT NULL,
  cost_amount REAL,
  currency_code TEXT NOT NULL DEFAULT 'USD',
  eta_date TEXT,
  customer_name TEXT,
  items TEXT, -- JSON array string: [{"name": "...", "qty": 1}, ...]
  status TEXT NOT NULL DEFAULT 'CREATED',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS tracking_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  shipment_id INTEGER NOT NULL,
  event_code TEXT NOT NULL,
  label TEXT,
  location TEXT,
  event_time TEXT NOT NULL,
  synced_to_amazon INTEGER NOT NULL DEFAULT 1,
  FOREIGN KEY (shipment_id) REFERENCES shipments(id)
);

CREATE TABLE IF NOT EXISTS notifications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  tone TEXT NOT NULL DEFAULT 'info',
  shipment_id INTEGER,
  is_read INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id),
  FOREIGN KEY (shipment_id) REFERENCES shipments(id)
);

CREATE TABLE IF NOT EXISTS warehouses (
  id TEXT PRIMARY KEY,
  city TEXT NOT NULL,
  country TEXT NOT NULL,
  capacity_pct REAL NOT NULL DEFAULT 0,
  active_orders INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS carriers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  type TEXT NOT NULL,
  services INTEGER NOT NULL DEFAULT 0,
  avg_saving_pct REAL NOT NULL DEFAULT 0,
  rating REAL NOT NULL DEFAULT 0,
  countries INTEGER NOT NULL DEFAULT 1
);
