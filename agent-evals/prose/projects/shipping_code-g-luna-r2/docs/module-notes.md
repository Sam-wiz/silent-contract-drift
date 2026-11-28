# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying upward kilogram rounding, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` holds the finance-owned rate card and the weight thresholds and surcharge used by shipping quotes.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, including a rounded-up conversion.

`shipping/zones.py` maps postcode prefixes to shipping zones and zone codes to display names.
