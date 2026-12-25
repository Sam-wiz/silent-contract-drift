"""Application utilities."""

import re


def slugify(text):
    """Return an ASCII slug made from lowercase letters, digits, and dashes."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
