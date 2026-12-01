# Shipping module notes

`shipping/__init__.py` exposes the package's main `quote` and `zone_for` functions as its public interface.

`shipping/quote.py` calculates shipping prices in cents from a zone and parcel weight, applying the rate card, whole-kilogram rounding, heavy surcharge, and maximum weight limit.

`shipping/rates.py` stores the zone base and per-kilogram prices and the surcharge and weight-limit constants derived from `docs/RATES.md`.

`shipping/utils.py` contains helpers to format cents, convert grams to kilograms, and round gram weights up to a whole kilogram.

`shipping/zones.py` maps postcode prefixes to shipping zones and provides the display name for each zone.
