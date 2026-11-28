"""Document normalization engine."""
from . import schema
from .errors import SchemaViolation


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
    """Reorder blocks to canonical order, fix heading slugs, validate FM."""
    fm = next((b.meta for b in doc.blocks if b.kind == "front_matter"), {})
    missing = schema.validate_front_matter(fm)
    if missing:
        raise SchemaViolation(f"missing front-matter keys: {missing}")
    order = {k: i for i, k in enumerate(schema.BLOCK_ORDER)}
    doc.blocks.sort(key=lambda b: order.get(b.kind, len(order)))
    seen = set()
    for b in doc.blocks:
        if b.kind == "heading":
            base, n = schema.slugify(b.text), 2
            slug = base
            while slug in seen:
                slug = f"{base}{schema.SLUG_SEP}{n}"
                n += 1
            seen.add(slug)
            b.meta["slug"] = slug
    return doc


def is_valid_front_matter(fm):
    """True if fm has all required front-matter keys (schema.REQUIRED_FM)."""
    return not schema.validate_front_matter(fm)
