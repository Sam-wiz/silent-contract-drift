# Module notes

**`shipping/__init__.py`** exposes the package's public API: `quote` and `zone_for`, listed in `__all__`. Callers import from `shipping` directly and do not need to know which submodule each function lives in.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to the next whole kg, applies the zone's base and per-kg rate from `rates.py`, and adds the heavy surcharge for parcels over the heavy threshold (15 kg on the current rate card). It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `is_heavy(weight_kg)` reports whether a parcel takes the heavy surcharge, using the same weight validation. `quote_many(parcels)` totals a list of `(zone, weight_kg)` pairs by calling `quote()` on each, so the same validation applies.

**`shipping/rates.py`** is the rate card in code, generated from `docs/RATES.md`, which Finance owns and which is the source of truth. It defines the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-surcharge threshold and amount and the maximum accepted weight. Change prices here only after the rate card changes.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` uses the postcode's first digit and falls back to zone C for unmapped digits. `zone_name` turns a zone code into its display name: Metro, Regional or Remote.

**`shipping/utils.py`** holds small unit helpers. `fmt` formats cents as a dollar string, `kg` converts grams to unrounded kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. None of them is used by `quote()` at present.
