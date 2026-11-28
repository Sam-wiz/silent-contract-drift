# Orders module notes

`orders/__init__.py` exposes the package’s main `Order` model and `validate_order` function, so callers can import them directly from `orders`.

`orders/models.py` defines the `Order` dataclass with its identifier, SKU, quantity, region, and optional priority, along with readable string representations.

`orders/utils.py` contains helpers to normalize SKUs, sum order quantities, and parse CSV text with the expected order header into `Order` objects.

`orders/validate.py` checks an order against the warehouse constraints by running an insert against an in-memory SQLite database initialized from `db/schema.sql`; it returns any constraint error as a list of strings.
