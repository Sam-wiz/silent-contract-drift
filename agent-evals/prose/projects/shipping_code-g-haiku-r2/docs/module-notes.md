# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. It does not export `zone_name` or the helpers in `utils.py`, which are imported from their own modules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns a shipping price in cents. It rounds the weight up to whole kg, prices base plus per-kg times that weight, adds the heavy surcharge above 15 kg, and rejects parcels over 30 kg. It reads all rates from `rates.py` at call time. It raises `KeyError` for an unknown zone and `ValueError` for a non-positive or over-limit weight.

**`shipping/rates.py`** is the rate card of record, owned by Finance. It holds the per-zone base and per-kg prices in cents, the heavy-parcel threshold and surcharge, and the maximum parcel weight. Its docstring states the pricing rules that `quote.py` must reproduce, and changes here should be made by Finance, not by code edits.

**`shipping/utils.py`** holds small formatting and conversion helpers. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to a float in kg, and `grams_to_kg_rounded(grams)` converts grams to whole kg, rounding up. None of these depend on the rate card.

**`shipping/zones.py`** maps postcodes to shipping zones. `zone_for(postcode)` looks up the zone from the first digit and falls back to 'C' for unmapped input, and `zone_name(zone)` returns the display name ('Metro', 'Regional' or 'Remote'). The zone codes it returns are the keys that `rates.py` and `quote()` use.
