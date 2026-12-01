# Module notes

## `orders/__init__.py`
Package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`.

## `orders/models.py`
Defines the `Order` dataclass (`id`, `sku`, `quantity`, `region`, `priority`, with `priority` defaulting to 0). It has explicit `__repr__` and `__str__` methods: `repr` is the constructor-style form, `str` a short human-readable line. It holds data only and performs no validation.

## `orders/validate.py`
Holds `validate_order(order)`, which returns a list of error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql` (SKU length 6–16, quantity 1–250, region NA/EU/APAC/LATAM, priority 0/1/2) and applies no normalisation. Quantity and priority must be real integers, which is slightly stricter than SQLite. The schema is the source of truth, and a test compares this function against a real SQLite insert.

## `orders/utils.py`
Small helpers. `normalize_sku` strips and uppercases a SKU. `total_units` sums quantities across orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, treating a blank priority as 0 and raising `ValueError` on malformed input. It does not validate, so run `validate_order` on its output.
