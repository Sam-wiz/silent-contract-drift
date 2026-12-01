# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` from `shipping.quote` and `zone_for` from `shipping.zones`, and lists them in `__all__`. Callers should import from `shipping` rather than the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It computes base plus per-kg cost on the weight rounded up to a whole kg, adds the heavy surcharge over 15 kg, and raises `ValueError` for an unknown zone, a non-positive or non-finite weight, or a weight over 30 kg. `is_heavy(weight_kg)` returns True for parcels over 15 kg, the threshold that triggers the surcharge, and validates weight the same way. `quote_many(parcels)` sums `quote` over an iterable of `(zone, weight_kg)` pairs and returns 0 for an empty one. All numbers come from `shipping/rates.py`.

**`shipping/rates.py`** is the rate card as code, generated from `docs/RATES.md`, which Finance owns and which is the source of truth. It defines the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-surcharge threshold and amount and the maximum accepted weight. If the rate card changes, update this file to match.

**`shipping/zones.py`** maps postcodes to zones with `zone_for`, which looks at the first digit and falls back to zone C for anything unrecognised. `zone_name` turns a zone code into its display name: Metro for A, Regional for B, Remote for C. It raises `ValueError` for other codes.

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to a float number of kilograms, and `grams_to_kg_rounded` converts grams to a whole kg, rounding up.
