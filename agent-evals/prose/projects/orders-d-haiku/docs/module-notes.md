# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` and declares them in `__all__`, so callers can write `from orders import Order, validate_order` without knowing the submodule layout.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default `0`). It adds a human-readable `__str__` and a constructor-style `__repr__`. The class does no validation on construction; the rules live in `validate.py`.

## `orders/validate.py`

Holds `validate_order(order)`, which returns a list of error strings (empty when valid). It mirrors the CHECK and NOT NULL constraints in `db/schema.sql`: SKU length 6–16, quantity 1–250 (exposed as `max_quantity()`), region exactly `NA`/`EU`/`APAC`/`LATAM`, and priority 0/1/2. It deliberately rejects floats and bools for integer fields, which SQLite would coerce, and it does not check `id`, which the schema leaves unconstrained. `split_bulk(order)` breaks an over-limit quantity into consecutive rows of `max_quantity()` with ids suffixed `-1`, `-2`, and so on; an order that fits, or has a non-integer or non-positive quantity, comes back unchanged as `[order]`.

## `orders/utils.py`

General helpers: `normalize_sku` (strip and uppercase), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser converts quantity and priority to integers, treats an empty priority as `0`, and raises `ValueError` with the line number on bad input. It does not validate business rules, so callers should pass results through `validate_order`.
