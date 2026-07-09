"""All SQL queries live here — mirrors the Node connector's
adapters/existingSystem.js convention, so this is the one file to edit if
you swap SQLite for a different database later."""
import json
from typing import Any

from .db import get_connection


def _row_to_dict(row) -> dict:
    return dict(row) if row is not None else None


def calculate_rate(origin_country: str, destination_country: str, weight_kg: float) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute(
            """SELECT * FROM rate_cards
               WHERE origin_country = ? AND destination_country = ?
                 AND ? BETWEEN min_weight_kg AND max_weight_kg
               ORDER BY price_amount ASC LIMIT 1""",
            (origin_country, destination_country, weight_kg),
        ).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def create_local_shipment(user_id: int, package_client_reference_id: str, amazon_order_id: str | None,
                           origin_country: str, destination_country: str, weight_kg: float) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO shipments
               (user_id, package_client_reference_id, amazon_order_id, origin_country, destination_country, weight_kg, status)
               VALUES (?, ?, ?, ?, ?, ?, 'CREATED')""",
            (user_id, package_client_reference_id, amazon_order_id, origin_country, destination_country, weight_kg),
        )
        conn.commit()
    finally:
        conn.close()


def attach_amazon_ids(package_client_reference_id: str, amazon_shipment_id: str | None, amazon_tracking_id: str | None) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE shipments SET amazon_shipment_id = ?, amazon_tracking_id = ? WHERE package_client_reference_id = ?",
            (amazon_shipment_id, amazon_tracking_id, package_client_reference_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_open_shipments() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT id, amazon_tracking_id, package_client_reference_id, status FROM shipments
               WHERE amazon_tracking_id IS NOT NULL AND status NOT IN ('DELIVERED', 'CANCELLED')"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def record_tracking_event_if_new(shipment_id: int, event_code: str, location: str | None, event_time: str) -> bool:
    conn = get_connection()
    try:
        existing = conn.execute(
            "SELECT id FROM tracking_events WHERE shipment_id = ? AND event_code = ? AND event_time = ?",
            (shipment_id, event_code, event_time),
        ).fetchone()
        if existing:
            return False
        conn.execute(
            "INSERT INTO tracking_events (shipment_id, event_code, location, event_time, synced_to_amazon) VALUES (?, ?, ?, ?, 1)",
            (shipment_id, event_code, location, event_time),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def update_shipment_status(amazon_tracking_id: str, status: str) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE shipments SET status = ? WHERE amazon_tracking_id = ?", (status, amazon_tracking_id))
        conn.commit()
    finally:
        conn.close()


def create_user(company_name: str, email: str, password_hash: str) -> dict:
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users (company_name, email, password_hash) VALUES (?, ?, ?)",
            (company_name, email, password_hash),
        )
        conn.commit()
        return {"id": cur.lastrowid, "companyName": company_name, "email": email}
    finally:
        conn.close()


def find_user_by_email(email: str) -> dict | None:
    conn = get_connection()
    try:
        # Case-insensitive at the SQL level (not just relying on callers to
        # lowercase first) so accounts created before that normalization was
        # added still log in correctly regardless of the case used.
        row = conn.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def find_user_by_id(user_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute("SELECT id, company_name, email FROM users WHERE id = ?", (user_id,)).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def list_shipments(user_id: int, status: str | None = None, q: str | None = None) -> list[dict]:
    conn = get_connection()
    try:
        clauses = ["user_id = ?"]
        params: list[Any] = [user_id]
        if status and status != "All":
            clauses.append("status = ?")
            params.append(status)
        if q:
            clauses.append("(package_client_reference_id LIKE ? OR destination_country LIKE ?)")
            params.extend([f"%{q}%", f"%{q}%"])
        rows = conn.execute(
            f"SELECT * FROM shipments WHERE {' AND '.join(clauses)} ORDER BY created_at DESC", params
        ).fetchall()
        results = []
        for r in rows:
            d = dict(r)
            d["items"] = json.loads(d["items"]) if d.get("items") else []
            results.append(d)
        return results
    finally:
        conn.close()


def get_shipment_by_id(user_id: int, shipment_id: int) -> dict | None:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM shipments WHERE id = ? AND user_id = ?", (shipment_id, user_id)).fetchone()
        if not row:
            return None
        shipment = dict(row)
        shipment["items"] = json.loads(shipment["items"]) if shipment.get("items") else []
        events = conn.execute(
            "SELECT event_code, label, location, event_time FROM tracking_events WHERE shipment_id = ? ORDER BY event_time ASC",
            (shipment_id,),
        ).fetchall()
        shipment["trackingEvents"] = [dict(e) for e in events]
        return shipment
    finally:
        conn.close()


def list_notifications(user_id: int) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC", (user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def mark_notification_read(user_id: int, notification_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?", (notification_id, user_id))
        conn.commit()
    finally:
        conn.close()


def mark_all_notifications_read(user_id: int) -> None:
    conn = get_connection()
    try:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()


def list_warehouses() -> list[dict]:
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM warehouses").fetchall()]
    finally:
        conn.close()


def list_carriers() -> list[dict]:
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM carriers").fetchall()]
    finally:
        conn.close()


def get_analytics(user_id: int) -> dict:
    conn = get_connection()
    try:
        totals = conn.execute(
            "SELECT COUNT(*) AS totalShipments, COALESCE(SUM(cost_amount), 0) AS totalSpend FROM shipments WHERE user_id = ?",
            (user_id,),
        ).fetchone()

        monthly = conn.execute(
            """SELECT strftime('%m', created_at) AS month_num, strftime('%Y', created_at) as year,
                      COUNT(*) AS value
               FROM shipments WHERE user_id = ?
               GROUP BY year, month_num ORDER BY year, month_num LIMIT 6""",
            (user_id,),
        ).fetchall()
        month_names = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        monthly_volume = [{"month": month_names[int(r["month_num"])], "value": r["value"]} for r in monthly]

        spend_rows = conn.execute(
            """SELECT carrier AS name, COALESCE(SUM(cost_amount), 0) AS spend
               FROM shipments WHERE user_id = ? AND carrier IS NOT NULL
               GROUP BY carrier ORDER BY spend DESC LIMIT 6""",
            (user_id,),
        ).fetchall()

        perf = conn.execute(
            """SELECT
                 SUM(CASE WHEN status = 'Delivered' THEN 1 ELSE 0 END) AS delivered,
                 SUM(CASE WHEN status = 'Delivered' AND eta_date IS NOT NULL AND date(updated_at) <= eta_date THEN 1 ELSE 0 END) AS onTime,
                 SUM(CASE WHEN status = 'Exception' THEN 1 ELSE 0 END) AS exceptions,
                 COUNT(*) AS total
               FROM shipments WHERE user_id = ?""",
            (user_id,),
        ).fetchone()

        delivered = perf["delivered"] or 0
        total = perf["total"] or 0
        return {
            "totalShipments": totals["totalShipments"],
            "totalSpend": totals["totalSpend"],
            "monthlyVolume": monthly_volume,
            "spendByCarrier": [dict(r) for r in spend_rows],
            "onTimeDeliveryPct": round((perf["onTime"] or 0) / delivered * 1000) / 10 if delivered > 0 else None,
            "exceptionRatePct": round((perf["exceptions"] or 0) / total * 1000) / 10 if total > 0 else None,
        }
    finally:
        conn.close()
