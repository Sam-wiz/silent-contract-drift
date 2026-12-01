# Module notes

**`shipping/__init__.py`** exposes the public API: `quote`, `zone_for` and `zone_name`, listed in `__all__`. Callers should import from the `shipping` package rather than from the submodules.

**`shipping/quote.py`** holds `quote(zone, weight_kg)`, which returns the price in cents. It rejects unknown zones, non-positive weights and weights over 30 kg with `ValueError`, then rounds the weight up to whole kg, adds base plus per-kg cost, and adds the heavy surcharge for parcels over 15 kg. `quote_many(parcels)` sums `quote()` over a collection of `(zone, weight_kg)` pairs, so one bad parcel fails the whole call. Its numbers come from `rates.py`, which mirrors `docs/RATES.md`.

**`shipping/rates.py`** is the rate card in code: the per-zone base and per-kg prices in `RATES`, plus the surcharge amount, the surcharge threshold and the maximum weight. It is generated from `docs/RATES.md`, which Finance owns, so changes to prices should start there and then be copied here.

**`shipping/zones.py`** maps postcodes to zones. `zone_for` takes the first digit of a postcode and returns zone A, B or C, falling back to C for anything unrecognised. `zone_name` turns a zone code into its label: Metro, Regional or Remote.

**`shipping/utils.py`** has small helpers. `fmt` formats cents as a dollar string, `kg` converts grams to kilograms without rounding, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up. Nothing in the package currently calls `grams_to_kg_rounded`, since `quote()` already takes kilograms.
