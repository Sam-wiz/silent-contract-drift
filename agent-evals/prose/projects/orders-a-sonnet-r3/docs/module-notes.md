# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. Helpers in `orders.utils` are imported from that module directly.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has an explicit `__repr__` that round-trips through `eval` and a readable `__str__`. It holds data only and does no validation, so an `Order` can hold values the database would reject.

## `orders/validate.py`

`validate_order(order)` returns a list of error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql`, which the data team owns, and must accept exactly what the database accepts. Values are checked as given, with no stripping or case-folding, because the database sees the raw value. If the schema changes, this module must change with it. A test compares it against SQLite loaded with the real schema.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU. `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It converts `quantity` and `priority` to integers, treats a blank priority as 0, and raises `ValueError` on a bad header or non-integer value. It does not validate, so run `validate_order` on the results. `orders_from_csv` does not call `normalize_sku`; SKUs stay as written.
