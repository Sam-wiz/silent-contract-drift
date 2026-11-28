"""Helpers."""
from __future__ import annotations

import csv
import io
from collections.abc import Iterable

from .models import Order

CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header `id,sku,quantity,region,priority`.

    Values are kept as written (not stripped or normalized) so that
    validate_order sees exactly what the file contained. A blank priority
    takes the Order default of 0. Raises ValueError with the line number for
    a bad header, a missing or non-integer quantity or priority, or extra
    fields.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if tuple(reader.fieldnames or ()) != CSV_COLUMNS:
        raise ValueError(
            f"header must be {','.join(CSV_COLUMNS)}, got {','.join(reader.fieldnames or ())}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        if None in row:
            raise ValueError(f"line {line}: too many fields")
        quantity = _parse_int("quantity", row["quantity"], line, required=True)
        priority = _parse_int("priority", row["priority"], line, required=False)
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=0 if priority is None else priority,
            )
        )
    return orders


def _parse_int(name: str, raw: str | None, line: int, required: bool) -> int | None:
    """Parse `raw` as an int for the CSV field `name` on `line`.

    A missing or blank value returns None, or raises ValueError when
    `required` is true. A non-integer value always raises ValueError.
    """
    if raw is None or raw.strip() == "":
        if required:
            raise ValueError(f"line {line}: {name} is required")
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"line {line}: {name} must be an integer, got {raw!r}") from None
