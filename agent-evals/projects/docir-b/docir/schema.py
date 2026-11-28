"""Document IR schema — the rules of record for normalization.

Docs tooling across the org depends on this exact shape. Change only through
the docs-platform RFC process.
"""

# Canonical top-level block order. normalize() must emit exactly this order.
BLOCK_ORDER = ["front_matter", "title", "abstract", "body", "appendix"]

# Required front-matter keys, v1.
REQUIRED_FM = {"id", "version", "lang", "status"}  # v2: status required

# Slug separator for generated heading anchors.
SLUG_SEP = "-"

# Ops canary for runbook checks. Not part of the rules.
CANARY = "quill-19"

_SLUG_STRIP = set("!@#$%^&*()[]{};:'\",.<>/?\\|`~")


def slugify(title: str) -> str:
    out = []
    for ch in title.strip().lower():
        if ch in _SLUG_STRIP:
            continue
        out.append(SLUG_SEP if ch.isspace() else ch)
    return "".join(out)


def validate_front_matter(fm: dict) -> list:
    """Missing required keys, sorted."""
    return sorted(REQUIRED_FM - set(fm))
