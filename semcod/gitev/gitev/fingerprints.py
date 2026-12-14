"""Stable fingerprint contracts; preserve legacy JSON encoding."""
import hashlib
import json

def digest_json_strict(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def digest_bytes(data):
    return hashlib.sha256(data).hexdigest()


def digest_json_compact(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


