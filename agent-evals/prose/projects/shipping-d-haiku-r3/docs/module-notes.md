# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote`, `zone_for` and `zone_name` and declares them in `__all__`, so callers can write `from shipping import quote` without knowing the submodule layout.

**`shipping/quote.py`** — Computes the shipping price in cents. `quote(zone, weight_kg)` rounds the weight up to whole kg, adds the zone's base and per-kg amounts, and adds the heavy surcharge for parcels over 15 kg. It raises `ValueError` for an unknown zone, a non-positive weight, or a parcel over 30 kg. The prices come from `rates.py`, not from the markdown rate card directly.

**`shipping/rates.py`** — Holds the rate card as code: a `RATES` table mapping each zone to its base and per-kg prices in cents, plus the heavy-surcharge threshold, surcharge and maximum weight. Its header says it is generated from `docs/RATES.md`, but it is currently hand-written. `tests/test_smoke.py` parses the markdown table and fails if the two disagree, so `docs/RATES.md` remains the source of truth.

**`shipping/zones.py`** — Maps a postcode to a zone and a zone to a display name. `zone_for(postcode)` uses the first digit (1–2 → A, 3–4 → B, 5 → C) and falls back to C for anything else. `zone_name(zone)` returns Metro, Regional or Remote for A, B or C and raises `ValueError` otherwise. Note that the fallback means postcodes starting with 0 or 6–9 are priced as zone C.

**`shipping/utils.py`** — Small helpers. `fmt(cents)` formats cents as a dollar string, `kg(grams)` converts grams to kilograms without rounding, and `grams_to_kg_rounded(grams)` converts grams to whole kg rounded up. The last raises `ValueError` for negative input. `quote()` does not use the grams helpers; it takes its weight in kg directly.
