"""MCP server: operations assistant tools backed by SQLite demo data."""

from __future__ import annotations

import ops_db
from mcp.server.fastmcp import FastMCP

ops_db.seed_if_empty()

mcp = FastMCP(
    "acme-operations",
    instructions=(
        "Tools for customer support and sales operations at Acme Supply Co. "
        "Use customer and order IDs exactly as returned (e.g. CUST-1001, ORD-5002)."
    ),
)


@mcp.tool()
def search_customers(query: str) -> str:
    """Search customers by name, id, email, or industry."""
    results = ops_db.search_customers(query)
    if not results:
        return f"No customers matched '{query}'."
    return ops_db.dumps(results)


@mcp.tool()
def get_customer(customer_id: str) -> str:
    """Get full profile for a customer id (e.g. CUST-1001)."""
    customer = ops_db.get_customer(customer_id)
    if not customer:
        return f"Customer {customer_id} not found."
    return ops_db.dumps(customer)


@mcp.tool()
def get_order(order_id: str) -> str:
    """Get order status, total, and line items for an order id (e.g. ORD-5002)."""
    order = ops_db.get_order(order_id)
    if not order:
        return f"Order {order_id} not found."
    return ops_db.dumps(order)


@mcp.tool()
def list_customer_orders(customer_id: str) -> str:
    """List all orders for a customer, newest first."""
    customer = ops_db.get_customer(customer_id)
    if not customer:
        return f"Customer {customer_id} not found."
    orders = ops_db.list_customer_orders(customer_id)
    return ops_db.dumps({"customer": customer["name"], "orders": orders})


@mcp.tool()
def list_open_tickets(customer_id: str = "") -> str:
    """List open support tickets. Optionally filter by customer id."""
    tickets = ops_db.list_open_tickets(customer_id or None)
    return ops_db.dumps(tickets)


@mcp.tool()
def create_support_ticket(
    customer_id: str,
    subject: str,
    priority: str,
    description: str,
) -> str:
    """Create a new support ticket (priority: low, medium, high, urgent)."""
    try:
        ticket = ops_db.create_support_ticket(
            customer_id, subject, priority, description
        )
    except ValueError as exc:
        return str(exc)
    return ops_db.dumps(ticket)


@mcp.tool()
def account_summary(customer_id: str) -> str:
    """Executive snapshot: profile, open orders, pipeline value, open tickets."""
    try:
        summary = ops_db.account_summary(customer_id)
    except ValueError as exc:
        return str(exc)
    return ops_db.dumps(summary)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
