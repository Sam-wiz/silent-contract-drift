# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` and lists them in `__all__`, so callers can write `from shipping import quote` without knowing the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the price in cents. It rejects unknown zones, non-positive weights and parcels over 30 kg with `ValueError`. It rounds the weight up to whole kg, adds the zone's base and per-kg price, and adds the heavy surcharge when the billed weight is over 20 kg.

**`shipping/rates.py`** holds the rate card as constants: the `RATES` table of base and per-kg cents for zones A, B and C, the 20 kg surcharge threshold, the 500-cent surcharge and the 30 kg limit. It is a hand-copied version of `docs/RATES.md`, which Finance owns, so the two must be kept in sync by hand.

**`shipping/utils.py`** has general helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg rounded up. Nothing in `quote.py` calls these helpers yet.

**`shipping/zones.py`** maps postcodes to zones and zones to names. `zone_for` uses the postcode's first digit to choose zone A, B or C, and falls back to C for unmapped digits. `zone_name` returns Metro, Regional or Remote and raises `ValueError` for an unknown code.
