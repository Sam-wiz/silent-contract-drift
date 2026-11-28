# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` from `shipping.quote` and `zone_for` from `shipping.zones`, and lists them in `__all__`. Other names, such as `zone_name` and the rate constants, are not re-exported and must be imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in integer cents. It rounds the weight up to the next whole kg, applies the zone's base and per-kg rates, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs, so the surcharge applies per parcel; an empty list totals 0.

**`shipping/rates.py`** holds the rate card as constants, generated from `docs/RATES.md`, which Finance owns. It contains the `RATES` table of base and per-kg charges for zones A, B and C, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Change the numbers here only to match an update to the rate card.

**`shipping/zones.py`** maps postcodes to zones. `zone_for(postcode)` uses the postcode's first digit and falls back to zone C for anything it doesn't recognise. `zone_name(zone)` turns a zone code into its label: Metro for A, Regional for B, Remote for C. It raises `ValueError` for other codes.

**`shipping/utils.py`** holds small formatting and unit helpers. `fmt(cents)` formats an amount in cents as a dollar string. `kg(grams)` converts grams to kilograms without rounding. `grams_to_kg_rounded(grams)` converts grams to whole kilograms, rounding up, and raises `ValueError` for negative input.
