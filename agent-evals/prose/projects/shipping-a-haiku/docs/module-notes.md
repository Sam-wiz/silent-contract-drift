# Module notes

**`shipping/__init__.py`** exposes the public API: it re-exports `quote` from `shipping/quote.py` and `zone_for` from `shipping/zones.py`, and lists both in `__all__`. Callers can import from the package directly. The other helpers (`zone_name`, `fmt`, `grams_to_kg_rounded`) are not re-exported.

**`shipping/quote.py`** implements `quote(zone, weight_kg)`, which returns the shipping price in cents. It looks up the zone's base and per-kg rates in `shipping/rates.py`, rounds the weight up to whole kg, and adds the heavy surcharge for parcels over 20 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a weight over 30 kg. `quote_many` sums `quote` over a list of `(zone, weight_kg)` pairs and returns the total in cents, or 0 for an empty list.

**`shipping/rates.py`** holds the rate card as code: the `RATES` table keyed by zone letter, plus the surcharge amount, the 20 kg surcharge threshold, and the 30 kg weight limit. It is transcribed by hand from `docs/RATES.md`, which Finance owns, so the two must be kept in sync by hand.

**`shipping/utils.py`** contains small formatting and unit helpers: `fmt` turns cents into a dollar string, `kg` converts grams to a float in kilograms, and `grams_to_kg_rounded` converts grams to whole kg, rounding up, using integer math. The tests cover `fmt` and `grams_to_kg_rounded`; nothing tests `kg`. `quote()` does its own rounding and does not call these helpers.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` uses the postcode's first digit (1–2 give zone A, 3–4 give B, and 5 and anything else give C). `zone_name` maps a zone letter to its display name: Metro, Regional or Remote.
