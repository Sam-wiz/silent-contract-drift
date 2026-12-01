"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

ORDER_CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace stripped and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Columns may appear in any order, but all five must be present. An empty
    priority cell takes the Order default (0). Quantity and priority must be
    integers; a malformed row raises ValueError naming its line number.

    Values are not validated here; pass the result through validate_order.
    """
    reader = csv.DictReader(io.StringIO(text))
    header = reader.fieldnames
    if header is None:
        return []
    missing = [f for f in ORDER_CSV_FIELDS if f not in header]
    if missing:
        raise ValueError(f"CSV header is missing columns: {', '.join(missing)}")

    orders = []
    for row in reader:
        line = reader.line_num
        short = [f for f in ORDER_CSV_FIELDS if row.get(f) is None]
        if short:
            raise ValueError(f"line {line}: missing cells for {', '.join(short)}")
        try:
            quantity = int(row["quantity"])
            priority_cell = row["priority"].strip()
            priority = int(priority_cell) if priority_cell else Order.priority
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=priority,
            )
        )
    return orders
