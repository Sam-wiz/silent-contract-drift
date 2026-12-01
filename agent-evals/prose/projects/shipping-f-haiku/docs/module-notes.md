# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`.

**`shipping/quote.py`** — Prices a parcel. `quote(zone, weight_kg)` looks up the zone's base and per-kg rates in `shipping/rates.py`, rounds the weight up to a whole kg, adds the heavy surcharge above 15 kg, and returns cents. `is_heavy(weight_kg)` reports whether the surcharge applies. `quote_many(parcels)` sums `quote()` over a collection of `(zone, weight_kg)` pairs. Both raise `ValueError` for an unknown zone, a negative weight, or a weight over 30 kg.

**`shipping/rates.py`** — The rate card as code. `RATES` maps each zone to its base and per-kg prices in cents, and the constants hold the heavy-parcel threshold, surcharge and maximum weight. The source of truth is `docs/RATES.md`, which Finance owns, so changes start there.

**`shipping/zones.py`** — Postcode and zone handling. `zone_for(postcode)` maps the first digit of a postcode to zone A, B or C, falling back to C for any other digit. `zone_name(zone)` returns the display name "Metro", "Regional" or "Remote".

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to kilograms rounded up, raising `ValueError` for negative input.
