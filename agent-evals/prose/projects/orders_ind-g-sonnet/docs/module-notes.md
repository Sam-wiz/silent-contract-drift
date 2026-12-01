# Module notes

## `orders/__init__.py`

Package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has an explicit `__repr__` that lists every field and a `__str__` that gives a one-line summary, such as `Order o1: 2 x ABC123 [EU, priority 1]`. It holds data only and does no validation.

## `orders/validate.py`

App-side validation. `validate_order(order)` returns a list of human-readable error strings, empty when the order is valid, with one error per failing field. `max_quantity()` returns the per-row quantity limit (currently 250). `split_bulk(order)` splits an order over that limit into several valid orders with ids suffixed `-1`, `-2`, and so on, or returns `[order]` unchanged if it already fits. It mirrors the CHECK constraints in `db/schema.sql` (the data team's source of truth): `sku` is 6 to 16 characters, `quantity` is 1 to 250, `region` is `NA`, `EU`, `APAC` or `LATAM`, and `priority` is 0, 1 or 2. Values are checked as given, with no stripping or case folding, and wrong types are rejected. `id` is not checked, because uniqueness can only be enforced at insert time. If the schema changes, this module must change with it.

## `orders/utils.py`

Helpers. `normalize_sku` strips whitespace and uppercases a SKU. `total_units` sums `quantity` over a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. It keeps values as written, treats an empty priority as 0, and raises `ValueError` on a bad header, a malformed row or a non-integer number. It does not check schema ranges, which is left to `validate_order`.
