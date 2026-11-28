# Shipping module notes

`shipping/__init__.py` exposes the package's main postcode lookup and shipping quote functions as its public interface.

`shipping/quote.py` validates a zone and parcel weight, rounds the weight up to a whole kilogram, and calculates the shipping price in cents using the rate table and surcharge rules.

`shipping/rates.py` stores the zone base and per-kilogram prices, heavy-parcel surcharge, and maximum accepted weight generated from the finance-owned rate card in `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as a dollar amount, convert grams to kilograms, and round gram weights up to whole kilograms.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to display names.
