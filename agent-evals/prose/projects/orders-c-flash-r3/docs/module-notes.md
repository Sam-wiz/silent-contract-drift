# Module notes

## `orders/__init__.py`

Package entry point. Re-exports `Order` from `models` and `validate_order` from `validate` via `__all__`, so callers can do `from orders import Order, validate_order`. It contains no logic of its own.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). `__repr__` gives a constructor-style string and `__str__` a human-readable summary. It is a plain data holder — no validation lives here.

## `orders/utils.py`

Small helpers: `normalize_sku` (strip + uppercase), `total_units` (sum quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. `orders_from_csv` does no validation — malformed input raises, and parsed orders should go through `validate_order`.

## `orders/validate.py`

`validate_order(order)` returns a list of human-readable error strings (empty when valid). It mirrors the CHECK constraints in `db/schema.sql`: non-null `id`, `sku` length 6–16, `quantity` numerically between 1 and `max_quantity()` (250), `region` in {NA, EU, APAC, LATAM}, `priority` in {0, 1, 2}. `max_quantity()` exposes the warehouse's per-row quantity ceiling, and `split_bulk(order)` chunks an over-limit order into DB-acceptable orders with `-1`, `-2`, … id suffixes. Its contract is to accept exactly what the database accepts, so app-side rejection never disagrees with insert-time enforcement.
