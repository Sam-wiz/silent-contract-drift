# Module notes

**`shipping/__init__.py`** exposes the public API: `quote` and `zone_for` are re-exported from their modules, and `__all__` lists exactly those two names. Callers should import from the package rather than from the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the shipping price in integer cents. It rounds weight up to the next whole kg, prices it as base plus per-kg for the zone, adds the heavy surcharge when the rounded weight is over the threshold, and rejects unknown zones, non-positive weights and parcels over the maximum weight with `ValueError`. All numbers come from `rates.py`; nothing is hard-coded here.

**`shipping/rates.py`** is the rate card of record and is owned by Finance. It defines the per-zone base and per-kg prices, the heavy-parcel threshold and surcharge, and the maximum accepted weight. Changes to prices belong here, and `quote.py` should pick them up without code changes.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` looks at the first digit of a postcode and falls back to zone C for unlisted digits. `zone_name` converts a zone code to its display name (Metro, Regional or Remote) and raises `ValueError` for unknown codes.

**`shipping/utils.py`** contains small formatting and conversion helpers. `fmt` turns cents into a dollar string, `kg` converts grams to a float in kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up, and rejects negative input.
