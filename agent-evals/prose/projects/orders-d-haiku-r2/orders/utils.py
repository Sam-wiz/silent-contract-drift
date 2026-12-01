"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

ORDER_CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` over all `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with the header `id,sku,quantity,region,priority` into Orders.

    An empty `priority` cell means the default (0). Orders are not validated
    here; pass them through `validate_order` if needed. Raises ValueError on a
    wrong header or a malformed row, naming the line.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ORDER_CSV_HEADER:
        raise ValueError(
            f"expected header {','.join(ORDER_CSV_HEADER)}, got {reader.fieldnames}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"line {line}: expected {len(ORDER_CSV_HEADER)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] != "" else 0
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from exc
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
