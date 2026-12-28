"""Fake payment provider. No real money moves, ever.

Each order is charged at most once: charging the same order again returns
the original payment instead of a new one. (The shop has been burned by
double charges before.)
"""

import uuid

_payments: dict[str, str] = {}


def charge(order_key: str, amount: int, currency: str) -> str:
    if amount <= 0:
        raise ValueError("amount must be positive")
    if order_key in _payments:
        return _payments[order_key]
    payment_id = f"pay_{uuid.uuid4().hex[:12]}"
    _payments[order_key] = payment_id
    return payment_id
