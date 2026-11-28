# Shipping module notes

`shipping/__init__.py` exposes the package's main quote and postcode-to-zone lookup functions as its public interface.

`shipping/quote.py` calculates a shipping price in cents from a zone and parcel weight, applying the rate-card rounding, surcharge, and weight limit.

`shipping/rates.py` stores the zone base and per-kilogram rates along with the heavy-parcel surcharge and maximum accepted weight, transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, either directly or rounded up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
