# Module notes

**`shipping/__init__.py`** exposes the package's public API: `quote` and `zone_for`. Callers should import from `shipping` rather than from the submodules.

**`shipping/quote.py`** implements `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to the next whole kg, applies the base and per-kg rates for the zone, adds the heavy surcharge over the threshold in `rates.py`, and rejects unknown zones, non-positive weights, and parcels over the maximum with `ValueError`. It also provides `quote_many(parcels)`, which totals a collection of `(zone, weight_kg)` pairs by calling `quote()` on each, and `is_heavy(weight_kg)`, which reports whether a parcel takes the heavy surcharge. Prices come from `rates.py`.

**`shipping/rates.py`** is the rate card of record and is owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Change prices here, not in the code that uses them.

**`shipping/zones.py`** maps a postcode to a zone code (A, B or C) by its first digit, falling back to C for unrecognised prefixes. It also converts a zone code to its display name ('Metro', 'Regional' or 'Remote').

**`shipping/utils.py`** holds small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up.
