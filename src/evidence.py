"""Strict JSON and byte identities at the deployment boundary."""

import hashlib
import json
import math
from pathlib import Path


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def invalid(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def loads(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)


def read(path):
    return loads(Path(path).read_text())


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(value, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)
