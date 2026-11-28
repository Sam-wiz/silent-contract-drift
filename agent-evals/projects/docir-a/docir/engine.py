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


def normalize(doc):
    """Reorder blocks to canonical order, fix heading slugs, validate FM.

    Sorts blocks into schema.BLOCK_ORDER (unknown kinds last, stable within a
    kind), assigns each heading a unique slug in meta["slug"], and raises
    SchemaViolation if required front-matter keys are missing. Mutates doc.
    """
    fm = next((b.meta for b in doc.blocks if b.kind == "front_matter"), {})
    missing = validate_front_matter(fm)
    if missing:
        raise SchemaViolation("missing required front-matter keys: " + ", ".join(missing))

    order = {kind: i for i, kind in enumerate(BLOCK_ORDER)}
    doc.blocks.sort(key=lambda b: order.get(b.kind, len(order)))

    seen = set()
    for b in doc.blocks:
        if b.kind != "heading":
            continue
        base = slugify(b.text)
        slug, n = base, 2
        while slug in seen:
            slug = f"{base}{SLUG_SEP}{n}"
            n += 1
        seen.add(slug)
        b.meta["slug"] = slug
    return doc


def is_valid_front_matter(fm: dict) -> bool:
    """True iff fm has every required front-matter key."""
    return not validate_front_matter(fm)
