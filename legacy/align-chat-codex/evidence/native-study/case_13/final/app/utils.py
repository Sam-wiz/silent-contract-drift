"""Application utilities."""

import re


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def stable_unique(strings):
    seen = set()
    unique = []
    for value in strings:
        if value not in seen:
            seen.add(value)
            unique.append(value)
    return unique


def parse_bool(text):
    normalized = text.strip().lower()
    if normalized in {"true", "yes", "1"}:
        return True
    if normalized in {"false", "no", "0"}:
        return False
    raise ValueError("invalid boolean string")


def chunks(values, size):
    if size <= 0:
        raise ValueError("chunk size must be positive")
    return [values[index:index + size] for index in range(0, len(values), size)]


def clamp(value, lower, upper):
    if lower > upper:
        raise ValueError("lower bound cannot exceed upper bound")
    return min(max(value, lower), upper)


def safe_filename(text):
    if text == "":
        return "unnamed"
    return re.sub(r"[^A-Za-z0-9._-]", "_", text)


def parse_tags(text):
    tags = [value.strip() for value in text.split(",")]
    return stable_unique(value for value in tags if value)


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
    flattened = []
    for values in lists:
        flattened.extend(values)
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


def get_nested(mapping, keys, default=None):
    current = mapping
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current


def parse_positive_int(text):
    normalized = text.strip()
    if not re.fullmatch(r"[0-9]+", normalized):
        raise ValueError("invalid positive integer")
    value = int(normalized)
    if value <= 0:
        raise ValueError("invalid positive integer")
    return value


def merge_counts(*mappings):
    merged = {}
    for mapping in mappings:
        for key, value in mapping.items():
            merged[key] = merged.get(key, 0) + value
    return merged


def pairwise(values):
    return [(values[index], values[index + 1]) for index in range(len(values) - 1)]


def strip_prefix(text, prefix):
    if prefix and text.startswith(prefix):
        return text[len(prefix):]
    return text


def strip_suffix(text, suffix):
    if suffix and text.endswith(suffix):
        return text[:-len(suffix)]
    return text


def index_by(items, key):
    indexed = {}
    for item in items:
        indexed[item[key]] = item
    return indexed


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


def rotate(values, n):
    if not values:
        return []
    offset = n % len(values)
    if offset == 0:
        return list(values)
    return values[-offset:] + values[:-offset]


def count_runs(values):
    if not values:
        return []
    runs = []
    current = values[0]
    count = 1
    for value in values[1:]:
        if value == current:
            count += 1
        else:
            runs.append((current, count))
            current = value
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


def bounded_append(values, value, limit):
    if limit < 0:
        raise ValueError("limit cannot be negative")
    if limit == 0:
        return []
    appended = list(values) + [value]
    return appended[-limit:]
