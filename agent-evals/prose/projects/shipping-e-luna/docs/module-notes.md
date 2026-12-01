# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying rounded-up kilogram pricing, the heavy-parcel surcharge, and the maximum weight limit.

`shipping/rates.py` stores the zone base and per-kilogram charges along with the surcharge and weight-limit constants sourced from `docs/RATES.md`.

`shipping/utils.py` provides helpers to format cents as dollars and convert grams to kilograms, including rounding up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and maps zone codes to their display names.
