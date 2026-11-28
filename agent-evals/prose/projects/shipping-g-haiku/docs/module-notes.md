# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` and declares them in `__all__`. `zone_name`, the rate constants and the helpers in `utils.py` are not re-exported; import them from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, adds the base charge and per-kg charge for the zone, and adds the heavy surcharge above 15 kg. It rejects unknown zones, non-positive weights and anything over 30 kg with `ValueError`. All of its numbers come from `shipping/rates.py`. `quote_many(parcels)` takes an iterable of `(zone, weight_kg)` pairs and returns the sum of `quote()` for each, so it applies the same rules and raises the same errors. `is_heavy(weight_kg)` returns whether a parcel takes the surcharge (billed weight above 15 kg), using the same validation as `quote()`.

**`shipping/rates.py`** contains the rate card as code: the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-surcharge threshold and amount and the maximum weight. It mirrors `docs/RATES.md`, which finance owns, and has to be updated by hand whenever that file changes. It has no logic of its own.

**`shipping/utils.py`** has three small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to a float number of kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. None of them are used by `quote()`.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks at the first digit of a postcode (1–2 → A, 3–4 → B, anything else → C). `zone_name` turns a zone code into a display name (A → Metro, B → Regional, C → Remote) and raises `ValueError` for unknown codes. Both use module-level dictionaries, `PREFIX_ZONES` and `ZONE_NAMES`.
