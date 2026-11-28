# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`, and it defines `__all__` to list those two names as the public API.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, applies the base and per-kg rates for the zone, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `is_heavy` returns True when a parcel takes the heavy surcharge, using the same rounding and validation as `quote`. `quote_many` takes an iterable of `(zone, weight_kg)` pairs and returns the sum of their `quote` prices in cents, with an empty iterable totalling 0.

**`shipping/rates.py`** is the rate card in code: the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-surcharge threshold and amount and the maximum accepted weight. It is generated from `docs/RATES.md`, which Finance owns, so the values here should change only when that document does.

**`shipping/utils.py`** has small formatting and conversion helpers. `fmt` turns cents into a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up and rejecting negative input.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for` uses the postcode's first digit and falls back to zone C for unmapped digits. `zone_name` returns the human-readable name for a zone code: Metro, Regional or Remote.
