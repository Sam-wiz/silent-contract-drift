# Module notes

**`shipping/__init__.py`** — Package entry point. Re-exports `quote`, `zone_for` and `zone_name` so callers can write `from shipping import quote`.

**`shipping/quote.py`** — Implements `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds the weight up to whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge above 15 kg, and rejects parcels over 30 kg with `ValueError`. Unknown zones raise `KeyError`.

**`shipping/rates.py`** — The rate card of record, owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Change prices here, not in `quote.py`.

**`shipping/utils.py`** — Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kg as a float, and `grams_to_kg_rounded` converts grams to whole kg rounded up.

**`shipping/zones.py`** — Maps a postcode to a zone code by its first digit (`zone_for`, defaulting to zone "C"), and maps a zone code to its display name (`zone_name`: A is Metro, B is Regional, C is Remote).
