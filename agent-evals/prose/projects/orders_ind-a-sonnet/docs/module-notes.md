# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. The helpers in `orders.utils` are not re-exported and are imported from their own module.

## `orders/models.py`

Defines the `Order` dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods: `repr` gives the constructor-style form and `str` gives a short human-readable line. It does no validation, so an `Order` can hold values the database would reject.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of error strings (empty when the order is valid). It mirrors the CHECK constraints in `db/schema.sql`: SKU length 6-12, quantity 1-99, region one of `NA`/`EU`/`APAC`, priority 0/1/2. It must accept exactly what the database accepts, so when the schema changes, update the constants at the top of this module. `id` is not checked. Booleans are rejected for `quantity` and `priority`, even though SQLite would store them as 1 and 0.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases a SKU, and `total_units` sums `quantity` over a collection of orders. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, turning a blank priority into 0 and raising `ValueError` for a missing column or a non-integer `quantity`/`priority`. It does not validate against the schema; run `validate_order` on the results for that.
