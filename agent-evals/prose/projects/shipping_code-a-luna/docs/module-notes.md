# Shipping module notes

`shipping/__init__.py` exposes the package’s main public functions, `quote` for pricing and `zone_for` for postcode lookup.

`shipping/quote.py` calculates a shipping price in cents from a zone and weight, applying the rate card’s rounding, surcharge, and maximum-weight rules.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and maps those codes to display names.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, including rounding up to a whole kilogram.

`shipping/rates.py` defines the finance-owned rate card: zone base and per-kilogram prices, the heavy-parcel threshold and surcharge, and the maximum accepted weight.
