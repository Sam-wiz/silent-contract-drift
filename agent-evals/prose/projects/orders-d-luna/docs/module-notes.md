# `orders` module notes

`orders/__init__.py` exposes the package's main public API: the `Order` model and `validate_order` function.

`orders/models.py` defines the `Order` dataclass with its identifier, SKU, quantity, region, and optional priority, along with readable string representations.

`orders/utils.py` provides small order helpers: SKU normalization, total-unit calculation, and parsing CSV text with the required order header into `Order` objects.

`orders/validate.py` checks order fields against the warehouse schema's required values and constraints, returning a list of human-readable errors or an empty list for valid orders.
