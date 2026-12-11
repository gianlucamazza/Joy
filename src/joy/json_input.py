"""Small, strict JSON boundary for research-only local input."""
import json
from math import isfinite

MAX_INPUT_BYTES = 1024 * 1024


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(_):
    raise ValueError("Non-standard JSON number")


def _finite_float(value):
    parsed = float(value)
    if not isfinite(parsed):
        raise ValueError("Number outside finite float range")
    return parsed


def load_json(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("JSON file exceeds limit")
    return json.loads(
        raw.decode("utf-8"),
        object_pairs_hook=_unique_pairs,
        parse_constant=_reject_constant,
        parse_float=_finite_float,
    )
