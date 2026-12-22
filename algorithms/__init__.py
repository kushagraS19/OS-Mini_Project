"""Compression algorithms package for File Compression Utility."""

from algorithms import deflate, huffman, lzw

ALGORITHMS = {
    "huffman": {
        "id": 1,
        "name": "Huffman Coding",
        "module": huffman,
        "level_descriptions": {
            "low": "Optimal prefix-free coding (level does not alter Huffman output).",
            "medium": "Optimal prefix-free coding (level does not alter Huffman output).",
            "high": "Optimal prefix-free coding (level does not alter Huffman output).",
        },
        "supports_levels": False,
    },
    "lzw": {
        "id": 2,
        "name": "LZW (Lempel-Ziv-Welch)",
        "module": lzw,
        "level_descriptions": {
            "low": "12-bit max dictionary (4,096 entries) — faster, lower memory.",
            "medium": "14-bit max dictionary (16,384 entries) — balanced.",
            "high": "16-bit max dictionary (65,536 entries) — better compression on larger files.",
        },
        "supports_levels": True,
    },
    "deflate": {
        "id": 3,
        "name": "Deflate (zlib)",
        "module": deflate,
        "level_descriptions": {
            "low": "zlib level 1 — fastest compression.",
            "medium": "zlib level 6 — balanced speed and ratio.",
            "high": "zlib level 9 — maximum Deflate compression.",
        },
        "supports_levels": True,
    },
}

ALGORITHM_ID_TO_KEY = {info["id"]: key for key, info in ALGORITHMS.items()}
VALID_LEVELS = ("low", "medium", "high")


def get_algorithm_module(algorithm_key: str):
    """Return the module implementing compress/decompress for the given key."""
    key = algorithm_key.lower()
    if key not in ALGORITHMS:
        raise ValueError(f"Unsupported compression algorithm: {algorithm_key}")
    return ALGORITHMS[key]["module"]
