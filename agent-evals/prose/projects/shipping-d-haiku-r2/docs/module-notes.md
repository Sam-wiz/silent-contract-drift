# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` and lists them in `__all__`, so callers can import them directly from `shipping`. It contains no logic of its own.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It validates the zone and weight (it rejects unknown zones, non-positive weights and anything over 30 kg), rounds the weight up to a whole kg, adds the base and per-kg charges for the zone, and adds the 500-cent surcharge for parcels over 15 kg. The rules come from `docs/RATES.md`. The module also has `quote_many`, which sums quotes for a list of parcels, and `is_heavy`, which reports whether a parcel takes the surcharge.

**`shipping/rates.py`** holds the rate card as constants: the `RATES` table of base and per-kg cents for zones A, B and C, plus `HEAVY_THRESHOLD_KG`, `HEAVY_SURCHARGE_CENTS` and `MAX_WEIGHT_KG`. It is written by hand, not generated, despite its header comment, and `docs/RATES.md` (owned by Finance) remains the source of truth. It currently holds the 2026-09 revision: zone C at 1100/175 and a 15 kg surcharge threshold. A test checks that these values match the card, so any change must be made in both places.

**`shipping/zones.py`** maps postcodes to zones and zones to display names. `zone_for` looks up the zone from the postcode's first digit and falls back to zone C for anything unmapped. `zone_name` returns Metro, Regional or Remote for A, B or C and raises `ValueError` for any other code.

**`shipping/utils.py`** holds small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. It rejects negative grams. Nothing in the package currently calls these helpers except through tests.
