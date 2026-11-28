"""Helpers."""
import csv
import io

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return ``sku`` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: list[Order]) -> int:
    """Return the sum of ``quantity`` across ``orders``; 0 for an empty list."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header ``id,sku,quantity,region,priority``.

    Values are kept as given (no normalization, no validation; use
    ``validate_order`` for that). ``quantity`` and ``priority`` must be
    integers, except that an empty ``priority`` cell takes the default of 0.
    Blank lines are skipped. Raises ``ValueError`` with the line number on
    a bad header, a wrong field count, or a non-integer value.
    """
    rows = csv.reader(io.StringIO(text))
    try:
        header = [name.strip() for name in next(rows)]
    except StopIteration:
        raise ValueError("missing CSV header") from None
    if header != CSV_HEADER:
        raise ValueError(
            f"expected header {','.join(CSV_HEADER)}, got {','.join(header)}"
        )

    orders = []
    for row in rows:
        if not row:
            continue
        line = rows.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(
                f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}"
            )
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
        except ValueError:
            raise ValueError(
                f"line {line}: quantity must be an integer, got {quantity!r}"
            ) from None
        if priority.strip() == "":
            priority = 0
        else:
            try:
                priority = int(priority)
            except ValueError:
                raise ValueError(
                    f"line {line}: priority must be an integer, got {priority!r}"
                ) from None
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
