# Shipping module notes

`shipping/__init__.py` exposes `quote()` and `zone_for()` at the package level so callers can import them directly from `shipping`.

`shipping/quote.py` computes the price in cents for a zone and parcel weight. It rounds weight up for the per-kilogram charge, applies the heavy-parcel surcharge, and rejects parcels above the weight limit. `quote_many()` adds the individual quotes for a list of parcels.

`shipping/rates.py` stores the base and per-kilogram charges for each zone, along with the heavy-parcel threshold, surcharge, and maximum weight. Finance’s [rate card](RATES.md) is the source of truth for these values.

`shipping/utils.py` formats cents as a dollar string and converts grams to kilograms. `kg()` returns the fractional weight, and `grams_to_kg_rounded()` rounds up to a whole kilogram.

`shipping/zones.py` maps the first character of a postcode to a shipping zone, defaulting to C. It also maps A, B, and C to the display names Metro, Regional, and Remote.
