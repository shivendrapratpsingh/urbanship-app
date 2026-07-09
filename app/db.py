"""SQLite connection helper — no server, no password, just a file (urbanship.db).
Swap this module for a real MySQL/Postgres client later if you outgrow SQLite;
every other file only calls the functions below, never touches SQL directly
except adapters.py (mirrors the Node connector's existingSystem.js convention)."""
import sqlite3
import os
from . import config

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schema.sql")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    conn = get_connection()
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()
