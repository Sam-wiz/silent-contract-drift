# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order`, so callers can write `from orders import Order, validate_order` without knowing the submodules. It contains no logic of its own.

## `orders/models.py`

Defines `Order`, a dataclass with `id`, `sku`, `quantity`, `region`, and `priority` (default 0). Its `__repr__` gives an unambiguous eval-style form, and its `__str__` gives a short human-readable summary. The class performs no validation; that is handled in `validate.py`.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of readable error strings (empty when the order is valid). It mirrors `db/schema.sql` as SQLite evaluates it, including type coercion, so it accepts exactly what the database accepts. `id` is not checked because the schema places no constraint on it. The test suite checks this module against a real SQLite database built from the schema. `max_quantity()` returns the per-row quantity limit (250), and `split_bulk(order)` splits an over-limit order into pieces with ids suffixed `-1`, `-2`, and so on, each of which passes `validate_order`. An order within the limit comes back unchanged.

## `orders/utils.py`

Holds small helpers: `normalize_sku` (strip and uppercase), `total_units` (sum of quantities), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The parser checks the header and integer-valued numeric columns, and raises `ValueError` with a line number on malformed input. It does not run the schema rules; callers should pass results through `validate_order`.
