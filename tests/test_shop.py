import importlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from shop.catalog import load_catalog

REPO_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    import shop.main

    importlib.reload(shop.main)  # fresh database for every test
    return TestClient(shop.main.app)


def test_pricing_file_loads():
    catalog = load_catalog(REPO_ROOT / "pricing.txt")
    assert catalog.currency
    assert catalog.products
    assert all(p.price >= 0 for p in catalog.products.values())


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_products_match_pricing_file(client):
    catalog = load_catalog(REPO_ROOT / "pricing.txt")
    body = client.get("/products").json()
    assert {p["id"]: p["price"] for p in body["products"]} == {
        p.id: p.price for p in catalog.products.values()
    }


def test_cart_total(client):
    catalog = load_catalog(REPO_ROOT / "pricing.txt")
    first, second = list(catalog.products.values())[:2]
    client.post("/carts/c1/items", json={"product_id": first.id, "quantity": 2})
    body = client.post("/carts/c1/items", json={"product_id": second.id}).json()
    assert body["total"] == first.price * 2 + second.price


def test_unknown_product(client):
    assert client.post("/carts/c1/items", json={"product_id": "nope"}).status_code == 404


def test_empty_cart_checkout(client):
    assert client.post("/carts/empty/checkout").status_code == 400


def test_checkout_charges_once(client):
    product = next(iter(load_catalog(REPO_ROOT / "pricing.txt").products))
    client.post("/carts/c2/items", json={"product_id": product})
    first = client.post("/carts/c2/checkout").json()
    second = client.post("/carts/c2/checkout").json()
    assert first["payment_id"] == second["payment_id"]
