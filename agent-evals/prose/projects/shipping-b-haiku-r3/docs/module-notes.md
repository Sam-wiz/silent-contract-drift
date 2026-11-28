# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`. `zone_name` and `grams_to_kg_rounded` are not re-exported, so callers import them from `shipping.zones` and `shipping.utils`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the price in integer cents. It rounds weight up to a whole kg, adds the zone's base and per-kg charges, and adds the heavy surcharge when the raw weight is over 20 kg. It raises `ValueError` for an unknown zone, a non-positive or non-finite weight, or a weight over 30 kg.

**`shipping/rates.py`** holds the rate constants: the `RATES` table of base and per-kg cents for zones A, B and C, the heavy threshold and surcharge, and the 30 kg maximum. It is hand-transcribed from `docs/RATES.md`, which Finance owns, so the two must be kept in sync by hand.

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up. The last one raises `ValueError` for negative grams.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` uses the first digit of the postcode and falls back to zone C for unknown prefixes. `zone_name` turns a zone code into its label (Metro, Regional or Remote) and raises `ValueError` for an unknown code.
