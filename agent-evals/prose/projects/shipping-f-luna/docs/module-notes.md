# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying weight rounding, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` stores the zone base prices, per-kilogram prices, heavy surcharge, and maximum parcel weight transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as a dollar amount and convert grams to kilograms, including rounding up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
