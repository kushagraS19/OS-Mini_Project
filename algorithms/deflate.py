"""Deflate compression wrapper using Python's built-in `zlib` library.

Compression levels:
    - low:    zlib level 1 — fastest compression.
    - medium: zlib level 6 — balanced speed and compression ratio.
    - high:   zlib level 9 — maximum compression.
"""

from __future__ import annotations

import zlib

LEVEL_TO_ZLIB = {
    "low": 1,
    "medium": 6,
    "high": 9,
}


def compress(data: bytes, level: str = "medium") -> bytes:
    """Compress raw bytes using zlib (Deflate with zlib header/checksum)."""
    level_key = level.lower()
    if level_key not in LEVEL_TO_ZLIB:
        raise ValueError(f"Unsupported compression level: {level}")
    return zlib.compress(data, level=LEVEL_TO_ZLIB[level_key])


def decompress(payload: bytes) -> bytes:
    """Decompress bytes produced by `deflate.compress`."""
    try:
        return zlib.decompress(payload)
    except zlib.error as exc:
        raise ValueError(f"Corrupted Deflate payload: {exc}") from exc
