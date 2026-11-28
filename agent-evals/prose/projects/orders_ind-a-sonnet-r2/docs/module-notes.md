# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. It contains no logic of its own.

## `orders/models.py`

Defines the `Order` dataclass with the fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It carries no validation, so an `Order` can hold values the database would reject. It has a hand-written `__repr__` (the constructor-style form) and a one-line `__str__` for display.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql` (the data team owns that file and it is the source of truth): SKU length 6–16, quantity 1–250, region one of NA/EU/APAC/LATAM, priority 0/1/2. The limits are constants at the top of the module and must be updated by hand if the schema changes. `max_quantity()` returns the quantity limit that is enforced, and `split_bulk(order)` splits an over-limit order into pieces (ids suffixed `-1`, `-2`, …) that each fit, returning `[order]` unchanged if it already does. Values are checked as given, with no stripping or case-folding, and non-integer or boolean quantity and priority values are rejected.

## `orders/utils.py`

Holds small helpers. `orders_from_csv(text)` parses CSV with the header `id,sku,quantity,region,priority` into `Order` objects, converting quantity and priority to integers (blank priority becomes 0) and raising `ValueError` on malformed input. It does not validate ranges, so run `validate_order` on its results. `normalize_sku` strips whitespace and upper-cases a SKU, and `total_units` sums quantities over an iterable of orders.
