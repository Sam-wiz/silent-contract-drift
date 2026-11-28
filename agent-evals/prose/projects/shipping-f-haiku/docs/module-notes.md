# Module notes

**`shipping/__init__.py`** — The package entry point. It re-exports `quote` and `zone_for` so callers can write `from shipping import quote, zone_for`. It contains no logic of its own.

**`shipping/quote.py`** — Computes the shipping price in cents for a zone and parcel weight. It rounds weight up to whole kg, adds the per-kg charge on top of the zone's base, and applies the heavy surcharge above 15 kg. `quote_many` sums `quote` over a list of (zone, weight) pairs. It rejects unknown zones, non-positive weights and parcels over 30 kg with `ValueError`. Its prices come from `shipping/rates.py`, which in turn mirrors `docs/RATES.md`.

**`shipping/rates.py`** — The rate card as code: the `RATES` table of (base, per-kg) cents for zones A, B and C (revised 2026-09), plus the surcharge, heavy-threshold and maximum-weight constants. It was generated from `docs/RATES.md`, which Finance owns, so changes to pricing should start there.

**`shipping/zones.py`** — Maps a postcode to a zone code by its first digit, falling back to C for unrecognised prefixes. It also provides `zone_name`, which turns a zone code into a display name (Metro, Regional or Remote) and raises `ValueError` for unknown codes.

**`shipping/utils.py`** — Small helpers: `fmt` formats cents as a dollar string, `kg` converts grams to a float number of kilograms, and `grams_to_kg_rounded` converts grams to whole kilograms rounded up, rejecting negative input.
