"""Application utilities."""

import re


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def stable_unique(strings):
    seen = set()
    unique = []
    for string in strings:
        if string not in seen:
            seen.add(string)
            unique.append(string)
    return unique


def parse_bool(text):
    value = text.strip().lower()
    if value in {"true", "yes", "1"}:
        return True
    if value in {"false", "no", "0"}:
        return False
    raise ValueError("invalid boolean")


def chunks(items, size):
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [items[index : index + size] for index in range(0, len(items), size)]


def clamp(value, lower, upper):
    if lower > upper:
        raise ValueError("lower bound cannot exceed upper bound")
    return min(max(value, lower), upper)


def safe_filename(text):
    if text == "":
        return "unnamed"
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def parse_tags(text):
    tags = [tag.strip() for tag in text.split(",")]
    return stable_unique(tag for tag in tags if tag)


def partition(predicate, items):
    matching = []
    nonmatching = []
    for item in items:
        if predicate(item):
            matching.append(item)
        else:
            nonmatching.append(item)
    return matching, nonmatching


def flatten_once(lists):
    flattened = []
    for items in lists:
        flattened.extend(items)
    return flattened


def coalesce(*values):
    for value in values:
        if value is not None:
            return value
    return None


def invert_multimap(mapping):
    inverted = {}
    for key, values in mapping.items():
        for value in values:
            inverted.setdefault(value, []).append(key)
    return inverted


def get_nested(data, keys, default=None):
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def parse_positive_int(text):
    value = text.strip()
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError("invalid positive integer")
    number = int(value)
    if number <= 0:
        raise ValueError("invalid positive integer")
    return number


def merge_counts(*dicts):
    merged = {}
    for counts in dicts:
        for key, value in counts.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(items):
    values = list(items)
    return [(values[index], values[index + 1]) for index in range(len(values) - 1)]


def strip_prefix(text, prefix):
    if prefix == "":
        return text
    if text.startswith(prefix):
        return text[len(prefix) :]
    return text


def strip_suffix(text, suffix):
    if suffix == "":
        return text
    if text.endswith(suffix):
        return text[: -len(suffix)]
    return text


def index_by(items, key):
    return {item[key]: item for item in items}


def group_by(items, key):
    grouped = {}
    for item in items:
        grouped.setdefault(item[key], []).append(item)
    return grouped


def is_ascii_identifier(text):
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text) is not None


def round_up_multiple(value, step):
    if value < 0:
        raise ValueError("value must be nonnegative")
    if step <= 0:
        raise ValueError("step must be positive")
    return ((value + step - 1) // step) * step


def rotate(items, n):
    values = list(items)
    if not values:
        return []
    shift = n % len(values)
    if shift == 0:
        return values
    return values[-shift:] + values[:-shift]


def count_runs(items):
    iterator = iter(items)
    try:
        current = next(iterator)
    except StopIteration:
        return []

    runs = []
    count = 1
    for item in iterator:
        if item == current:
            count += 1
        else:
            runs.append((current, count))
            current = item
            count = 1
    runs.append((current, count))
    return runs


def parse_key_value(text):
    if "=" not in text:
        raise ValueError("missing equals sign")
    key, value = text.split("=", 1)
    key = key.strip()
    if key == "":
        raise ValueError("empty key")
    return key, value.strip()


def bounded_append(items, value, limit):
    if limit < 0:
        raise ValueError("limit must be nonnegative")
    if limit == 0:
        return []
    return (list(items) + [value])[-limit:]
