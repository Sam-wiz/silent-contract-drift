# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order`. Helpers in `utils` are imported from `orders.utils` directly.

## `orders/models.py`

Defines the `Order` dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods: the repr is the unambiguous constructor form, the str is a one-line readable summary. The model does no validation; it holds whatever values it is given.

## `orders/validate.py`

Provides `max_quantity()` (the largest quantity a row may carry), `split_bulk(order)` (splits an over-limit order into rows of at most that quantity, with ids suffixed `-1`, `-2`, and so on) and `validate_order(order)`, which returns a list of human-readable error strings (empty when the order is valid). It mirrors the CHECK constraints in `db/schema.sql`, which the data team owns and which is the source of truth: SKU of 6 to 16 characters, quantity 1 to 250, region one of NA, EU, APAC or LATAM, and priority 0, 1 or 2. Values are checked as given, with no stripping or case-folding, and wrong types (including `None` and booleans for integer fields) are rejected. If the schema changes, this module must change with it.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and upper-cases a SKU, `total_units` sums quantities across orders, and `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser keeps values as given and raises `ValueError` on a bad header, wrong column count or non-integer quantity or priority. It does not check constraints, so run `validate_order` on its results. Because `normalize_sku` changes the value, applying it before validation could make the app accept or reject differently from the database.
