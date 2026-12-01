# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote`, `zone_for` and `zone_name`, which are the only names callers should import from `shipping` directly.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the price in cents. It rounds the weight up to whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge over 15 kg, and raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. It also provides `quote_many`, which sums `quote` over a list of `(zone, weight_kg)` pairs, and `is_heavy`, which reports whether a parcel takes the heavy surcharge.

**`shipping/rates.py`** — The rate card as code: the `RATES` table of base and per-kg cents for each zone, plus the heavy-surcharge threshold and amount and the maximum weight. It is generated from `docs/RATES.md`, which Finance owns; change prices there first and then mirror them here.

**`shipping/zones.py`** — Maps a postcode to a shipping zone using its first digit (`zone_for`), with unmapped digits falling back to zone C. It also maps a zone to its display name (`zone_name`): Metro, Regional or Remote.

**`shipping/utils.py`** — Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kg, rounding up. Nothing in the package calls `grams_to_kg_rounded` yet.
