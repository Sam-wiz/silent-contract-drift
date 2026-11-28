# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the configured rounding, surcharge, and weight limit.

`shipping/rates.py` stores the rate card values and heavy-parcel surcharge and maximum-weight constants used by the quote calculation.

`shipping/utils.py` contains helpers for formatting cents as dollars and converting weights from grams to kilograms, including rounding up.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
