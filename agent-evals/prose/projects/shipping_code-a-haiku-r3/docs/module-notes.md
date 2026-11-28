# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. It holds no logic of its own.

**`shipping/quote.py`** implements `quote(zone, weight_kg)`, which returns the shipping price in cents, and `quote_many(parcels)`, which sums `quote` over a list of `(zone, weight_kg)` pairs. `quote` rounds weight up to a whole kg, applies the zone's base fee and per-kg rate from `rates.py`, adds the heavy surcharge above the threshold in `rates.py`, and raises `ValueError` for an unknown zone, a negative weight, or a parcel over the maximum weight in `rates.py`. It reads `rates.py` at call time, so Finance's edits take effect without code changes.

**`shipping/rates.py`** is the rate card of record and is owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Its docstring states the pricing rules. Code should change only when Finance changes this file, never to match a price locally.

**`shipping/utils.py`** holds small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for` uses the postcode's first digit and falls back to zone C for unknown digits. `zone_name` returns the readable name for a zone code (Metro, Regional or Remote) and raises `ValueError` for any other code.
