# Shipping module notes

`shipping/__init__.py` exposes the package's primary `quote` and `zone_for` functions for convenient imports.

`shipping/quote.py` calculates a shipping quote in cents using the selected zone's rates, rounds weight up to whole kilograms, adds the heavy-parcel surcharge, and rejects invalid zones or parcels above the weight limit.

`shipping/rates.py` stores the rate table and the heavy-parcel surcharge and maximum weight constants derived from `docs/RATES.md`.

`shipping/utils.py` provides small formatting and conversion helpers for cent amounts and parcel weights.

`shipping/zones.py` maps postcode prefixes to shipping zone codes and maps those codes to display names.
