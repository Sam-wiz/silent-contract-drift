# Module notes

**`orders/__init__.py`** marks `orders` as the package and re-exports the public names, `Order` and `validate_order`, through `__all__`. Callers can write `from orders import Order, validate_order` without knowing which submodule defines them.

**`orders/models.py`** defines `Order`, a plain dataclass with fields `id`, `sku`, `quantity`, `region` and `priority` (default `0`). It has no validation of its own: the dataclass accepts any values, so checking is left to `validate_order`. Its `__str__` gives a short readable summary and `__repr__` gives a constructor-style form.

**`orders/validate.py`** holds `validate_order`, which returns a list of readable error strings (empty when the order is valid). It mirrors the CHECK constraints in `db/schema.sql` exactly for values of the declared types, and it measures SKU length the way SQLite does, stopping at the first NUL. It is stricter than the schema where SQLite would coerce types (for example `'5'` for a quantity) and where the schema allows a NULL `id`. Duplicate IDs are not checked here.

**`orders/utils.py`** contains small helpers: `normalize_sku` (strip and upper-case), `total_units` (sum of quantities over any iterable of orders), and `orders_from_csv`, which parses CSV text with the header `id,sku,quantity,region,priority` into `Order` objects. The CSV parser converts types and raises `ValueError` with a line number on malformed input, but it does not run the schema checks, so pass its output through `validate_order` before inserting.
