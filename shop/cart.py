"""Cart operations."""

from __future__ import annotations

import sqlite3

from shop.catalog import Catalog


class UnknownProduct(Exception):
    pass


def add_item(conn: sqlite3.Connection, catalog: Catalog, cart_id: str, product_id: str, quantity: int) -> None:
    if product_id not in catalog.products:
        raise UnknownProduct(product_id)
    with conn:
        conn.execute(
            """
            INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)
            ON CONFLICT (cart_id, product_id) DO UPDATE SET quantity = quantity + excluded.quantity
            """,
            (cart_id, product_id, quantity),
        )


def get_items(conn: sqlite3.Connection, catalog: Catalog, cart_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT product_id, quantity FROM cart_items WHERE cart_id = ? ORDER BY product_id",
        (cart_id,),
    ).fetchall()
    items = []
    for row in rows:
        product = catalog.products.get(row["product_id"])
        if product is None:  # removed from pricing.txt since it was added
            continue
        items.append(
            {
                "product_id": product.id,
                "name": product.name,
                "quantity": row["quantity"],
                "unit_price": product.price,
                "subtotal": product.price * row["quantity"],
            }
        )
    return items


def total(items: list[dict]) -> int:
    return sum(item["subtotal"] for item in items)
