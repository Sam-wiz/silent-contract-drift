# Module notes

## `shipping/rates.py`

The rate card of record, mirroring `docs/RATES.md`: `RATES` maps each zone
(A/B/C) to a `(base cents, per-kg cents)` tuple, plus `HEAVY_SURCHARGE_CENTS`
(500, applied over 20 kg) and `MAX_WEIGHT_KG` (30, the rejection limit). If
finance updates `docs/RATES.md`, this file must change with it — it is the
only place pricing constants live.

## `shipping/quote.py`

`quote(zone, weight_kg)` is the public pricing entry point. It validates the
zone against `RATES`, rounds weight up to whole kilograms, rejects parcels
over 30 kg with `ValueError`, and returns the price in cents: base +
per-kg × rounded kg, plus the heavy surcharge when the rounded weight
exceeds 20 kg. Unknown zones also raise `ValueError`.

## `shipping/zones.py`

Postcode-to-zone mapping. `zone_for(postcode)` looks up the first digit
against `PREFIX_ZONES` (1–2 → A, 3–4 → B, 5 → C) and defaults to "C" for
anything else. `zone_name(zone)` maps a zone letter to its display name
(Metro / Regional / Remote) via `ZONE_NAMES`.

## `shipping/utils.py`

Small formatting/conversion helpers: `fmt(cents)` renders cents as a dollar
string like `$12.34`, `kg(grams)` is a plain grams→kg float conversion, and
`grams_to_kg_rounded(grams)` is the same conversion rounded up to a whole
kilogram.
