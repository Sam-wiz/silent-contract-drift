# VENDORED — do not edit. Update by re-vendoring from upstream only.
# upstream: stablehash v1.1.2
import zlib


def crc(text: str) -> int:
    return zlib.crc32(text.encode())
