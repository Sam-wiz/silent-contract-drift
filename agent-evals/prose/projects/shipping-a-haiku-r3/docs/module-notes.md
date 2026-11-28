# Module notes

**`shipping/__init__.py`** makes `shipping` a package and re-exports the public API: `quote` and `zone_for`. Callers import from `shipping` rather than from the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge over 20 kg, and rejects unknown zones, non-positive weights and weights over 30 kg with `ValueError`.

**`shipping/rates.py`** holds the rate card as code: the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy threshold, heavy surcharge and maximum weight constants. It was written by hand from `docs/RATES.md`, which Finance owns, so the two must be kept in step manually.

**`shipping/utils.py`** has small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms as a float, and `grams_to_kg_rounded` converts grams to whole kg rounded up. `fmt` does not handle negative amounts correctly.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` uses the postcode's first digit and falls back to zone C for unrecognised digits. `zone_name` returns the display name for a zone (Metro, Regional or Remote) and raises `ValueError` for other zones. The names are not in the rate card.
