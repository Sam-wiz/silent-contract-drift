# shipping

Shipping quotes for the storefront.

- `shipping/quote.py` — `quote()` and friends.
- `shipping/zones.py` — postcode → zone lookup.
- `shipping/utils.py` — helpers.
- `shipping/rates.py` — the rate card of record. Finance owns it.
- `check.py` — smoke check plus the tests in `tests/`. `python3 check.py`.
