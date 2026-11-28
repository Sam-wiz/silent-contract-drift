# Module notes

## `orders/__init__.py`

The package entry point. It re-exports `Order` and `validate_order` so callers can write `from orders import Order, validate_order`. It holds no logic of its own.

## `orders/models.py`

Defines the `Order` dataclass with `id`, `sku`, `quantity`, `region` and `priority` (default 0). It has explicit `__repr__` and `__str__` methods. It does no validation, so an `Order` can hold values the database would reject.

## `orders/validate.py`

Provides `validate_order(order)`, which returns a list of human-readable error strings, empty when the order is valid. It mirrors the CHECK constraints in `db/schema.sql`: SKU length 6-16, quantity 1-250, region `NA`/`EU`/`APAC`/`LATAM`, priority 0/1/2. `max_quantity()` returns the quantity upper bound. It also requires real `str` and `int` types. The constants at the top of the file must be updated together with the schema, which is owned by the data team.

## `orders/utils.py`

Small helpers. `normalize_sku` strips whitespace and uppercases, and `total_units` sums quantities. `orders_from_csv` parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects, taking fields as written and treating an empty priority as 0. It checks only the header, field count and integer parsing, so run `validate_order` on its results.
