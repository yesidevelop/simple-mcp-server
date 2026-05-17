"""SQLite backing store for the client demo (customers, orders, tickets)."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

DB_PATH = Path(__file__).resolve().parent / "data" / "operations.db"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                industry TEXT NOT NULL,
                contact_email TEXT NOT NULL,
                account_tier TEXT NOT NULL,
                annual_revenue_usd INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                status TEXT NOT NULL,
                total_usd REAL NOT NULL,
                placed_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                sku TEXT NOT NULL,
                product_name TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price_usd REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id)
            );

            CREATE TABLE IF NOT EXISTS support_tickets (
                id TEXT PRIMARY KEY,
                customer_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                priority TEXT NOT NULL,
                status TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            );
            """
        )


def seed_if_empty() -> bool:
    """Load demo records on first run. Returns True if seeding ran."""
    init_db()
    with connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        if count:
            return False

        customers = [
            ("CUST-1001", "Harbor Retail Group", "Retail", "ops@harbor-retail.com", "Enterprise", 4_200_000),
            ("CUST-1002", "Northwind Logistics", "Logistics", "billing@northwind.io", "Growth", 1_850_000),
            ("CUST-1003", "Summit Health Clinics", "Healthcare", "procurement@summit.health", "Enterprise", 3_100_000),
            ("CUST-1004", "Brightline Studios", "Media", "ap@brightline.tv", "Starter", 420_000),
            ("CUST-1005", "Greenfield Manufacturing", "Manufacturing", "supply@greenfield-mfg.com", "Growth", 2_400_000),
        ]
        conn.executemany(
            """
            INSERT INTO customers (id, name, industry, contact_email, account_tier, annual_revenue_usd)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            customers,
        )

        orders = [
            ("ORD-5001", "CUST-1001", "shipped", 18450.0, "2026-04-02T10:15:00Z"),
            ("ORD-5002", "CUST-1001", "processing", 9200.0, "2026-05-10T14:22:00Z"),
            ("ORD-5003", "CUST-1002", "delivered", 22100.0, "2026-03-18T09:05:00Z"),
            ("ORD-5004", "CUST-1003", "shipped", 15750.0, "2026-05-01T11:40:00Z"),
            ("ORD-5005", "CUST-1003", "on_hold", 6400.0, "2026-05-12T16:55:00Z"),
            ("ORD-5006", "CUST-1004", "cancelled", 1100.0, "2026-02-20T08:30:00Z"),
            ("ORD-5007", "CUST-1005", "processing", 19800.0, "2026-05-14T07:12:00Z"),
        ]
        conn.executemany(
            """
            INSERT INTO orders (id, customer_id, status, total_usd, placed_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            orders,
        )

        items = [
            ("ORD-5001", "SKU-PLT-A", "Steel pallet rack (set of 4)", 30, 245.0),
            ("ORD-5001", "SKU-LBL-2", "Thermal shipping labels", 120, 42.5),
            ("ORD-5002", "SKU-BOX-L", "Corrugated boxes — large", 500, 12.4),
            ("ORD-5003", "SKU-TRK-1", "Fleet GPS tracker", 45, 389.0),
            ("ORD-5004", "SKU-MED-7", "Sterile supply kit", 200, 62.0),
            ("ORD-5005", "SKU-MED-7", "Sterile supply kit", 80, 62.0),
            ("ORD-5006", "SKU-INK-9", "Wide-format ink cartridges", 12, 78.0),
            ("ORD-5007", "SKU-PLT-A", "Steel pallet rack (set of 4)", 40, 245.0),
            ("ORD-5007", "SKU-SFT-3", "Warehouse WMS license (annual)", 1, 3800.0),
        ]
        for order_id, sku, name, qty, price in items:
            conn.execute(
                """
                INSERT INTO order_items (order_id, sku, product_name, quantity, unit_price_usd)
                VALUES (?, ?, ?, ?, ?)
                """,
                (order_id, sku, name, qty, price),
            )

        tickets = [
            (
                "TKT-9001",
                "CUST-1001",
                "Delayed shipment ORD-5002",
                "high",
                "open",
                "Warehouse reports carrier pickup slip missing.",
                "2026-05-11T09:00:00Z",
            ),
            (
                "TKT-9002",
                "CUST-1003",
                "Invoice mismatch on ORD-5005",
                "medium",
                "open",
                "Customer reports billed qty 80 vs PO qty 100.",
                "2026-05-13T15:20:00Z",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO support_tickets
                (id, customer_id, subject, priority, status, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            tickets,
        )
    return True


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def search_customers(query: str, limit: int = 10) -> list[dict[str, Any]]:
    pattern = f"%{query.strip()}%"
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, name, industry, contact_email, account_tier, annual_revenue_usd
            FROM customers
            WHERE name LIKE ? OR id LIKE ? OR contact_email LIKE ? OR industry LIKE ?
            ORDER BY annual_revenue_usd DESC
            LIMIT ?
            """,
            (pattern, pattern, pattern, pattern, limit),
        ).fetchall()
    return _rows_to_dicts(rows)


def get_customer(customer_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            "SELECT * FROM customers WHERE id = ?",
            (customer_id.upper(),),
        ).fetchone()
    return dict(row) if row else None


def get_order(order_id: str) -> dict[str, Any] | None:
    with connect() as conn:
        order = conn.execute(
            "SELECT * FROM orders WHERE id = ?",
            (order_id.upper(),),
        ).fetchone()
        if not order:
            return None
        items = conn.execute(
            "SELECT sku, product_name, quantity, unit_price_usd FROM order_items WHERE order_id = ?",
            (order_id.upper(),),
        ).fetchall()
    payload = dict(order)
    payload["line_items"] = _rows_to_dicts(items)
    return payload


def list_customer_orders(customer_id: str) -> list[dict[str, Any]]:
    with connect() as conn:
        rows = conn.execute(
            """
            SELECT id, status, total_usd, placed_at
            FROM orders
            WHERE customer_id = ?
            ORDER BY placed_at DESC
            """,
            (customer_id.upper(),),
        ).fetchall()
    return _rows_to_dicts(rows)


def list_open_tickets(customer_id: str | None = None) -> list[dict[str, Any]]:
    with connect() as conn:
        if customer_id:
            rows = conn.execute(
                """
                SELECT id, customer_id, subject, priority, status, created_at
                FROM support_tickets
                WHERE status = 'open' AND customer_id = ?
                ORDER BY created_at DESC
                """,
                (customer_id.upper(),),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, customer_id, subject, priority, status, created_at
                FROM support_tickets
                WHERE status = 'open'
                ORDER BY created_at DESC
                """
            ).fetchall()
    return _rows_to_dicts(rows)


def create_support_ticket(
    customer_id: str,
    subject: str,
    priority: str,
    description: str,
) -> dict[str, Any]:
    customer = get_customer(customer_id)
    if not customer:
        raise ValueError(f"Unknown customer id: {customer_id}")

    priority = priority.lower()
    if priority not in {"low", "medium", "high", "urgent"}:
        raise ValueError("priority must be one of: low, medium, high, urgent")

    with connect() as conn:
        count = conn.execute("SELECT COUNT(*) FROM support_tickets").fetchone()[0]
        ticket_id = f"TKT-{9000 + count + 1}"
        created_at = _now()
        conn.execute(
            """
            INSERT INTO support_tickets
                (id, customer_id, subject, priority, status, description, created_at)
            VALUES (?, ?, ?, ?, 'open', ?, ?)
            """,
            (ticket_id, customer_id.upper(), subject, priority, description, created_at),
        )

    return {
        "id": ticket_id,
        "customer_id": customer_id.upper(),
        "subject": subject,
        "priority": priority,
        "status": "open",
        "created_at": created_at,
    }


def account_summary(customer_id: str) -> dict[str, Any]:
    customer = get_customer(customer_id)
    if not customer:
        raise ValueError(f"Unknown customer id: {customer_id}")

    orders = list_customer_orders(customer_id)
    tickets = list_open_tickets(customer_id)
    open_orders = [o for o in orders if o["status"] in {"processing", "on_hold"}]
    total_pipeline = sum(o["total_usd"] for o in open_orders)

    return {
        "customer": customer,
        "order_count": len(orders),
        "open_orders": open_orders,
        "open_ticket_count": len(tickets),
        "open_tickets": tickets,
        "pipeline_value_usd": round(total_pipeline, 2),
    }


def dumps(data: Any) -> str:
    return json.dumps(data, indent=2)
