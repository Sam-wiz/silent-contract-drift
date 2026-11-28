# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` and sets `__all__` to those two names. `zone_name` and the utility helpers are not re-exported, so callers import them from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to a whole kg, applies the zone's base and per-kg rates from `shipping/rates.py`, and adds the heavy surcharge above 15 kg. `quote_many` sums `quote` over a sequence of (zone, weight) pairs. Both raise `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg.

**`shipping/rates.py`** holds the rate card as constants: the `RATES` table of base and per-kg cents for zones A, B and C, the heavy threshold and surcharge, and the 30 kg maximum. It is hand-maintained from `docs/RATES.md`, which Finance owns and which is the source of truth. If the two disagree, the rate card wins.

**`shipping/utils.py`** has three small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up. The last one raises `ValueError` for negative input.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks up the zone from the postcode's first digit and defaults unknown prefixes to zone C. `zone_name` turns a zone code into its label: Metro for A, Regional for B, Remote for C. It raises `ValueError` for any other code.
