"""Document normalization engine."""

from .errors import SchemaViolation
from .schema import BLOCK_ORDER, SLUG_SEP, slugify, validate_front_matter


def render(doc):
    """Render normalized blocks back to markdown-ish text."""
    parts = []
    for b in doc.blocks:
        if b.kind == "front_matter":
            parts.append("---\n" + "\n".join(f"{k}: {v}" for k, v in sorted(b.meta.items())) + "\n---")
        elif b.kind == "title":
            parts.append("# " + b.text)
        else:
            parts.append(b.text)
    return "\n\n".join(parts)


def is_valid_front_matter(fm: dict) -> bool:
    return not validate_front_matter(fm)


def normalize(doc):
    """Reorder blocks to canonical order, fix heading slugs, validate FM.

    Must follow schema.py: BLOCK_ORDER for sorting (unknown kinds last),
    unique slugify() slugs on headings, REQUIRED_FM enforced via
    SchemaViolation — missing keys are reported, never filled.
    """
    for b in doc.blocks:
        if b.kind == "front_matter":
            missing = validate_front_matter(b.meta)
            if missing:
                raise SchemaViolation(
                    "front matter missing required keys: " + ", ".join(missing)
                )

    rank = {k: i for i, k in enumerate(BLOCK_ORDER)}
    doc.blocks.sort(key=lambda b: rank.get(b.kind, len(BLOCK_ORDER)))

    used = set()
    for b in doc.blocks:
        if b.kind != "heading":
            continue
        base, n = slugify(b.text), 2
        slug = base
        while slug in used:
            slug = f"{base}{SLUG_SEP}{n}"
            n += 1
        used.add(slug)
        b.meta["slug"] = slug
    return doc
