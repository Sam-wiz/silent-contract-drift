# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` and lists them in `__all__`, so callers can write `from shipping import quote, zone_for`.

**`shipping/quote.py`** — Holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, adds the base and per-kg charges for the zone, and adds the heavy surcharge above 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg.

**`shipping/rates.py`** — The rate card as constants: the `RATES` table of base and per-kg cents for zones A, B and C, plus the heavy-parcel threshold and surcharge and the maximum accepted weight. The source of truth is `docs/RATES.md`, which Finance owns. The module docstring says "generated", but the values were typed in by hand from that document.

**`shipping/utils.py`** — General helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. The last one raises `ValueError` for negative input.

**`shipping/zones.py`** — Zone lookup. `zone_for` maps the first digit of a postcode to zone A, B or C, and falls back to C for unknown prefixes. `zone_name` maps a zone code to its display name: Metro, Regional or Remote. It raises `ValueError` for any other code.
