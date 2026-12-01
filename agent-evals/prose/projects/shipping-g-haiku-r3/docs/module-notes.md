# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` so callers can import them directly from `shipping`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to a whole kg, adds the zone's base and per-kg rate, and adds the heavy surcharge above 15 kg. `quote_many` sums `quote` over a list of `(zone, weight_kg)` pairs. It raises `ValueError` for unknown zones, non-positive weights, and parcels over 30 kg.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-surcharge threshold, surcharge amount and weight limit. It is hand-copied from `docs/RATES.md`, which Finance owns, so the two must be kept in sync by hand.

**`shipping/zones.py`** maps postcodes to zones by their first digit (`zone_for`, falling back to C for unrecognised digits) and maps zone codes to display names (`zone_name`: Metro, Regional, Remote).

**`shipping/utils.py`** has small formatting and conversion helpers: `fmt` renders cents as a dollar string, `kg` converts grams to kilograms as a float, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. Nothing in the package currently calls `grams_to_kg_rounded`.
