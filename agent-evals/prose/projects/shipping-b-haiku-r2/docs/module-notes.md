# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` and declares them in `__all__`, so `from shipping import quote, zone_for` works. Other helpers, such as `zone_name` and `grams_to_kg_rounded`, are imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kilograms, adds the zone's base and per-kg rate, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg.

**`shipping/rates.py`** holds the rate card as constants: a `RATES` dict mapping each zone to its base and per-kg cents, plus the heavy-parcel threshold, the surcharge and the maximum weight. It was transcribed by hand from `docs/RATES.md`, which Finance owns, so the two must be kept in sync by hand.

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to a float number of kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. The last one raises `ValueError` for negative input.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks at the first character of a postcode and returns A, B or C, falling back to C for anything unrecognised. `zone_name` maps a zone code to its display name: Metro, Regional or Remote.
