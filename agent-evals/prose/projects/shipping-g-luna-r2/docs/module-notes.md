# Shipping module notes

`shipping/__init__.py` exposes the package's main postcode lookup and quote functions as its public interface.

`shipping/quote.py` validates a zone and parcel weight, rounds weight up to whole kilograms, and calculates the quote in cents using the configured rate card and heavy-parcel surcharge.

`shipping/rates.py` stores the per-zone base and per-kilogram prices, surcharge, and weight thresholds transcribed from `docs/RATES.md`.

`shipping/utils.py` provides helpers for formatting cents as dollars and converting grams to kilograms, either directly or rounded up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
