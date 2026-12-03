"""Common helpers without external service dependencies."""

import hashlib


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
