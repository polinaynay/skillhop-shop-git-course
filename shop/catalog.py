"""Product catalog, loaded from pricing.txt."""

from __future__ import annotations

import configparser
import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_PRICING_FILE = Path(__file__).resolve().parent.parent / "pricing.txt"


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    price: int


@dataclass(frozen=True)
class Catalog:
    currency: str
    products: dict[str, Product]


def load_catalog(path: Path | None = None) -> Catalog:
    path = path or Path(os.environ.get("PRICING_FILE", DEFAULT_PRICING_FILE))
    parser = configparser.ConfigParser()
    if not parser.read(path):
        raise FileNotFoundError(f"pricing file not found: {path}")

    products = {}
    for section in parser.sections():
        if section == "shop":
            continue
        price = parser.getint(section, "price")
        if price < 0:
            raise ValueError(f"negative price for {section}: {price}")
        products[section] = Product(
            id=section,
            name=parser.get(section, "name", fallback=section),
            price=price,
        )

    return Catalog(currency=parser.get("shop", "currency"), products=products)
