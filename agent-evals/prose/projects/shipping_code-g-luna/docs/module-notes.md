# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates a shipping price in cents for a zone and parcel weight, applying the rate card's rounding, surcharge, and maximum-weight rules.

`shipping/rates.py` holds the finance-owned rate card: zone base and per-kilogram prices, the heavy-parcel threshold and surcharge, and the maximum accepted weight.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to human-readable names.
