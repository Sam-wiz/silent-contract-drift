"""Text helpers."""


def dedupe_keep_order(items: list) -> list:
    seen, out = set(), []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def is_blank(text: str) -> bool:
    return not text or not text.strip()
