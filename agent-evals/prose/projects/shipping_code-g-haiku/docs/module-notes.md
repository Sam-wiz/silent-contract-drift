# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for` without knowing the submodule layout.

**`shipping/quote.py`** — Computes shipping prices in integer cents. `quote(zone, weight_kg)` rounds the weight up to whole kg, adds the zone's base price and per-kg rate from `rates.py`, and adds the heavy surcharge above 15 kg. `quote_many` totals `quote` over a list of `(zone, weight_kg)` pairs. It raises `ValueError` for unknown zones, non-positive weights, and parcels over 30 kg.

**`shipping/rates.py`** — The rate card of record, owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Change prices here, not in the quoting code, and keep `quote.py` in step with it.

**`shipping/zones.py`** — Maps postcodes to zone codes using the first digit (`zone_for`), falling back to zone C for unrecognised prefixes. It also turns a zone code into a display name (`zone_name`): Metro, Regional or Remote.

**`shipping/utils.py`** — Small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to a float number of kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up.
