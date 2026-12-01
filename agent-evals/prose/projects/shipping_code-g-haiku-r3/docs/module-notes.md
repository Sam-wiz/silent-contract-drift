# Module notes

**`shipping/__init__.py`** marks `shipping` as a package and re-exports `quote` and `zone_for` through `__all__`. `zone_name` lives in `zones.py` but is not re-exported, so callers import it from `shipping.zones`.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in cents. It rounds weight up to a whole kg, applies the zone's base and per-kg rates, adds the heavy surcharge above the rate card's heavy threshold, and raises `ValueError` for unknown zones, non-positive weights, and anything over the maximum weight. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs and returns the total in cents.

**`shipping/rates.py`** is the rate card of record that Finance owns. It defines the per-zone base and per-kg prices in cents, the heavy-surcharge threshold and amount, and the maximum accepted weight. Code that quotes shipping must reproduce it exactly, so changes should come from Finance.

**`shipping/utils.py`** contains small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to kilograms rounded up.

**`shipping/zones.py`** maps postcodes to zones with `zone_for`, which looks at the first digit and defaults unknown prefixes to zone C. `zone_name` returns the display name for a zone (Metro, Regional, or Remote) and raises `ValueError` for any other zone.
