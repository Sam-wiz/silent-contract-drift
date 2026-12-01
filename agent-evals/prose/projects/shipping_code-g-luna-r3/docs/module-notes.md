# Shipping module notes

`shipping/__init__.py` exposes the package’s main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and weight, applying the configured rate, weight rounding, heavy-parcel surcharge, and maximum-weight limit.

`shipping/rates.py` is the source of truth for per-zone base and per-kilogram prices, plus the heavy-parcel threshold, surcharge, and maximum accepted weight.

`shipping/utils.py` provides helpers to format cents as dollars, convert grams to kilograms, and round gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones, defaults unmatched postcodes to zone C, and maps zone codes to display names.
