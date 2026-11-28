# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote`, `zone_for` and `zone_name` so callers can write `from shipping import quote`. Helpers in `utils` and the rate constants in `rates` are not part of the top-level API.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in integer cents. It rejects unknown zones and weights that are zero, negative, NaN or over 30 kg. It rounds the weight up to a whole kg, applies the zone's base and per-kg prices, and adds the heavy surcharge for parcels over 20 kg. `quote_many(parcels)` sums `quote()` over a collection of `(zone, weight_kg)` pairs, so each parcel is priced on its own.

**`shipping/rates.py`** holds the rate card as constants: the `RATES` table of base and per-kg cents for each zone, the heavy threshold and surcharge, and the 30 kg maximum. The values are transcribed by hand from `docs/RATES.md`, which Finance owns. There is no generator, so this file must be edited by hand whenever that document changes.

**`shipping/utils.py`** contains small helpers. `fmt` formats cents as a dollar string. `kg` converts grams to kilograms without rounding. `grams_to_kg_rounded` converts grams to whole kg, rounding up, and rejects negative or NaN input. Nothing in the package currently calls `grams_to_kg_rounded`, and `quote()` takes kilograms directly.

**`shipping/zones.py`** maps postcodes to zones and zones to display names. `zone_for` uses the first digit of the postcode, with unknown prefixes falling back to zone C. `zone_name` maps A, B and C to Metro, Regional and Remote, and rejects any other code.
