# Shipping module notes

`shipping/__init__.py` exposes the package's main convenience API: `quote` for calculating a shipping price and `zone_for` for looking up a zone from a postcode.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, using the rate card, upward kilogram rounding, heavy-parcel surcharge, and maximum-weight limit.

`shipping/rates.py` is the finance-owned source of truth for each zone's base and per-kilogram prices, the heavy surcharge threshold and amount, and the maximum accepted weight.

`shipping/utils.py` provides small formatting and conversion helpers: formatting cents as dollars, converting grams to kilograms, and rounding gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and maps zone codes A, B, and C to the names Metro, Regional, and Remote.
