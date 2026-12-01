# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`. Other helpers, such as `zone_name` and the `utils` functions, are not re-exported and must be imported from their own modules.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to a whole kg, adds base plus per-kg cost from the rate table, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `quote_many` sums `quote` over a list of `(zone, weight_kg)` pairs and returns 0 for an empty list.

**`shipping/rates.py`** — Holds the rate card constants: the `RATES` table of base and per-kg cents by zone, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Its docstring says it is generated from `docs/RATES.md`, but there is no generator in the repo; the values were written by hand, so any change to the rate card must be copied across manually.

**`shipping/zones.py`** — Maps postcodes to zones with `zone_for`, using the first digit and falling back to zone C for unmapped digits. `zone_name` turns a zone code into its display name: Metro, Regional, or Remote. An unknown code raises `ValueError`.

**`shipping/utils.py`** — General helpers. `fmt` formats integer cents as a dollar string, `kg` converts grams to kilograms as a float, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up.
