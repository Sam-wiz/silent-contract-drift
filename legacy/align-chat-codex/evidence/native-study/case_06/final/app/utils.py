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
    raise ValueError(f"invalid boolean value: {text!r}")


def chunks(values, size):
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [values[index : index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    if lower > upper:
        raise ValueError("lower bound must not exceed upper bound")
    return max(lower, min(value, upper))


def safe_filename(text):
    if text == "":
        return "unnamed"
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def parse_tags(text):
    return stable_unique(tag for tag in (part.strip() for part in text.split(",")) if tag)


def partition(predicate, values):
    matching = []
    nonmatching = []
    for value in values:
        if predicate(value):
            matching.append(value)
        else:
            nonmatching.append(value)
    return matching, nonmatching


def flatten_once(lists):
    return [value for values in lists for value in values]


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


def get_nested(mapping, keys, default=None):
    current = mapping
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def parse_positive_int(text):
    value = text.strip()
    if not re.fullmatch(r"[0-9]+", value):
        raise ValueError(f"invalid positive integer: {text!r}")
    parsed = int(value)
    if parsed <= 0:
        raise ValueError(f"invalid positive integer: {text!r}")
    return parsed


def merge_counts(*mappings):
    merged = {}
    for mapping in mappings:
        for key, value in mapping.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(values):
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


def index_by(records, key):
    indexed = {}
    for record in records:
        indexed[record[key]] = record
    return indexed


def group_by(records, key):
    grouped = {}
    for record in records:
        grouped.setdefault(record[key], []).append(record)
    return grouped


def is_ascii_identifier(text):
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", text) is not None


def round_up_multiple(value, step):
    if value < 0:
        raise ValueError("value must be nonnegative")
    if step <= 0:
        raise ValueError("step must be positive")
    return ((value + step - 1) // step) * step


def rotate(values, n):
    if not values:
        return []
    offset = n % len(values)
    if offset == 0:
        return list(values)
    return list(values[-offset:] + values[:-offset])


def count_runs(values):
    runs = []
    iterator = iter(values)
    try:
        current = next(iterator)
    except StopIteration:
        return runs
    count = 1
    for value in iterator:
        if value == current:
            count += 1
        else:
            runs.append((current, count))
            current = value
            count = 1
    runs.append((current, count))
    return runs


def parse_key_value(text):
    key, separator, value = text.partition("=")
    if separator == "":
        raise ValueError("missing equals sign")
    key = key.strip()
    if key == "":
        raise ValueError("key must not be empty")
    return key, value.strip()


def bounded_append(values, value, limit):
    if limit < 0:
        raise ValueError("limit must not be negative")
    if limit == 0:
        return []
    appended = list(values)
    appended.append(value)
    return appended[-limit:]
