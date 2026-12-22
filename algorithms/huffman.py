"""Huffman Coding implementation from scratch.

Compression levels:
    Huffman Coding builds optimal prefix-free codes from exact byte frequencies.
    It does not have an adjustable speed-vs-ratio tradeoff knob, so "low",
    "medium", and "high" all produce the same deterministic Huffman encoding.
"""

from __future__ import annotations

from collections import Counter
import heapq
import struct
from typing import Dict, Optional, Tuple

VALID_LEVELS = ("low", "medium", "high")


class _HuffmanNode:
    """Binary tree node used for building and traversing a Huffman tree."""

    __slots__ = ("freq", "symbol", "left", "right")

    def __init__(
        self,
        freq: int,
        symbol: Optional[int] = None,
        left: Optional["_HuffmanNode"] = None,
        right: Optional["_HuffmanNode"] = None,
    ) -> None:
        self.freq = freq
        self.symbol = symbol
        self.left = left
        self.right = right


def _build_huffman_tree(freq_items: list[tuple[int, int]]) -> _HuffmanNode:
    """Build a deterministic Huffman tree from sorted (symbol, frequency) pairs."""
    heap: list[tuple[int, int, _HuffmanNode]] = []
    uid = 0

    for symbol, count in freq_items:
        node = _HuffmanNode(freq=count, symbol=symbol)
        heapq.heappush(heap, (count, uid, node))
        uid += 1

    while len(heap) > 1:
        freq1, _, left = heapq.heappop(heap)
        freq2, _, right = heapq.heappop(heap)
        merged = _HuffmanNode(freq=freq1 + freq2, left=left, right=right)
        heapq.heappush(heap, (merged.freq, uid, merged))
        uid += 1

    return heap[0][2]


def _build_code_table(root: _HuffmanNode) -> Dict[int, Tuple[int, int]]:
    """Map each byte value (0..255) to (code_int, bit_length)."""
    if root.symbol is not None:
        # Single unique symbol edge case: assign 1-bit code 0.
        return {root.symbol: (0, 1)}

    codes: Dict[int, Tuple[int, int]] = {}
    stack: list[tuple[_HuffmanNode, int, int]] = [(root, 0, 0)]

    while stack:
        node, code, length = stack.pop()
        if node.symbol is not None:
            codes[node.symbol] = (code, length)
            continue
        if node.right is not None:
            stack.append((node.right, (code << 1) | 1, length + 1))
        if node.left is not None:
            stack.append((node.left, code << 1, length + 1))

    return codes


def compress(data: bytes, level: str = "medium") -> bytes:
    """Compress raw bytes using Huffman Coding.

    Note: Huffman Coding has no tunable compression levels; `level` is
    validated for interface consistency and does not change the output.
    """
    if level.lower() not in VALID_LEVELS:
        raise ValueError(f"Unsupported compression level: {level}")

    orig_len = len(data)
    if orig_len == 0:
        return struct.pack("!Q", 0)

    counts = Counter(data)
    freq_items = sorted(counts.items())  # Sorted by byte value for determinism.
    root = _build_huffman_tree(freq_items)
    codes = _build_code_table(root)

    # Header: orig_len (8B) + num_unique (2B) + [(symbol 1B, freq 8B), ...]
    header = bytearray(struct.pack("!QH", orig_len, len(freq_items)))
    for symbol, count in freq_items:
        header.extend(struct.pack("!BQ", symbol, count))

    # Pack variable-length prefix codes into bytes (MSB first).
    encoded = bytearray()
    bit_buf = 0
    bit_count = 0

    for byte_val in data:
        code_int, code_len = codes[byte_val]
        bit_buf = (bit_buf << code_len) | code_int
        bit_count += code_len

        while bit_count >= 8:
            bit_count -= 8
            encoded.append((bit_buf >> bit_count) & 0xFF)
            bit_buf &= (1 << bit_count) - 1

    if bit_count > 0:
        encoded.append((bit_buf << (8 - bit_count)) & 0xFF)

    return bytes(header) + bytes(encoded)


def decompress(payload: bytes) -> bytes:
    """Decompress bytes produced by `huffman.compress`."""
    if len(payload) < 8:
        raise ValueError("Corrupted Huffman payload: missing length header.")

    (orig_len,) = struct.unpack("!Q", payload[:8])
    if orig_len == 0:
        if len(payload) != 8:
            raise ValueError("Corrupted Huffman payload: unexpected trailing data.")
        return b""

    if len(payload) < 10:
        raise ValueError("Corrupted Huffman payload: missing symbol table header.")

    (num_unique,) = struct.unpack("!H", payload[8:10])
    if num_unique == 0 or num_unique > 256:
        raise ValueError("Corrupted Huffman payload: invalid symbol count.")

    table_end = 10 + num_unique * 9
    if len(payload) < table_end:
        raise ValueError("Corrupted Huffman payload: truncated frequency table.")

    freq_items: list[tuple[int, int]] = []
    offset = 10
    total_freq = 0
    for _ in range(num_unique):
        symbol, count = struct.unpack("!BQ", payload[offset : offset + 9])
        if count == 0:
            raise ValueError("Corrupted Huffman payload: zero-frequency symbol.")
        freq_items.append((symbol, count))
        total_freq += count
        offset += 9

    if total_freq != orig_len:
        raise ValueError("Corrupted Huffman payload: frequency sum mismatch.")

    freq_items.sort(key=lambda item: item[0])
    bitstream = payload[table_end:]

    # Fast path for single unique byte files.
    if num_unique == 1:
        expected_bytes = (orig_len + 7) // 8
        if len(bitstream) < expected_bytes:
            raise ValueError("Corrupted Huffman payload: truncated bitstream.")
        return bytes([freq_items[0][0]]) * orig_len

    root = _build_huffman_tree(freq_items)
    output = bytearray()
    node = root

    for byte_val in bitstream:
        for shift in range(7, -1, -1):
            bit = (byte_val >> shift) & 1
            node = node.left if bit == 0 else node.right
            if node is None:
                raise ValueError("Corrupted Huffman payload: invalid tree traversal.")
            if node.symbol is not None:
                output.append(node.symbol)
                if len(output) == orig_len:
                    return bytes(output)
                node = root

    raise ValueError("Corrupted Huffman payload: unexpected end of bitstream.")
