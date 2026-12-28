"""The shop: a small online store, used throughout the DevOps track."""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from shop import cart, db, payment
from shop.catalog import load_catalog

app = FastAPI(title="Shop")
catalog = load_catalog()
conn = db.connect()


class AddItem(BaseModel):
    product_id: str
    quantity: int = Field(default=1, ge=1, le=100)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def list_products():
    return {
        "currency": catalog.currency,
        "products": [vars(p) for p in catalog.products.values()],
    }


@app.post("/carts/{cart_id}/items", status_code=201)
def add_to_cart(cart_id: str, item: AddItem):
    try:
        cart.add_item(conn, catalog, cart_id, item.product_id, item.quantity)
    except cart.UnknownProduct:
        raise HTTPException(status_code=404, detail=f"unknown product: {item.product_id}")
    return view_cart(cart_id)


@app.get("/carts/{cart_id}")
def view_cart(cart_id: str):
    items = cart.get_items(conn, catalog, cart_id)
    return {"cart_id": cart_id, "items": items, "total": cart.total(items), "currency": catalog.currency}


@app.post("/carts/{cart_id}/checkout")
def checkout(cart_id: str):
    existing = conn.execute("SELECT * FROM orders WHERE cart_id = ?", (cart_id,)).fetchone()
    if existing:
        return dict(existing)

    items = cart.get_items(conn, catalog, cart_id)
    if not items:
        raise HTTPException(status_code=400, detail="cart is empty")

    amount = cart.total(items)
    payment_id = payment.charge(cart_id, amount, catalog.currency)
    with conn:
        conn.execute(
            "INSERT INTO orders (cart_id, total, payment_id) VALUES (?, ?, ?)",
            (cart_id, amount, payment_id),
        )
    return dict(conn.execute("SELECT * FROM orders WHERE cart_id = ?", (cart_id,)).fetchone())
