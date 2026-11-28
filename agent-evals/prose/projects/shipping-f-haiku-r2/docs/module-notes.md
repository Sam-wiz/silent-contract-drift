# Module notes

**`shipping/__init__.py`** is the package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. It holds no logic of its own.

**`shipping/rates.py`** holds the rate card as constants: the `RATES` table of base and per-kg prices by zone, the 15 kg heavy-surcharge threshold and its 500-cent charge, and the 30 kg maximum weight. It mirrors `docs/RATES.md`, which Finance owns and which is the source of truth. Any change to the card has to be made in both places.

**`shipping/quote.py`** implements `quote(zone, weight_kg)`, which returns the price in cents. `quote_many(parcels)` sums `quote()` over a list of `(zone, weight_kg)` pairs. It validates the zone, rejects weights that are zero, negative or over 30 kg, rounds the weight up to whole kg, and adds the surcharge when the weight is over 15 kg. It reads all prices from `rates.py`.

**`shipping/zones.py`** maps postcodes to zone codes with `zone_for`, based on the first digit, and falls back to zone C for unrecognised digits. `zone_name` converts a zone code to its display name (Metro, Regional or Remote) and raises `ValueError` for an unknown code.

**`shipping/utils.py`** holds small formatting and unit helpers. `fmt` renders cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms, rounding up. `grams_to_kg_rounded` does not reject negative input.
