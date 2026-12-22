"""LZW (Lempel-Ziv-Welch) compression implementation from scratch.

Compression levels:
    - low:    max_bits = 12 (up to 4,096 dictionary entries) — faster, less memory.
    - medium: max_bits = 14 (up to 16,384 dictionary entries) — balanced.
    - high:   max_bits = 16 (up to 65,536 dictionary entries) — captures longer
              repeated patterns for better compression on larger files.

Variable-width codes start at 9 bits and grow up to `max_bits`. When the
dictionary reaches `2 ** max_bits`, a CLEAR code (256) is emitted and both
encoder and decoder reset their dictionaries in lockstep.
"""

from __future__ import annotations

import struct

CLEAR_CODE = 256
FIRST_FREE_CODE = 257

LEVEL_TO_MAX_BITS = {
    "low": 12,
    "medium": 14,
    "high": 16,
}


def compress(data: bytes, level: str = "medium") -> bytes:
    """Compress raw bytes using variable-width LZW with dictionary reset."""
    level_key = level.lower()
    if level_key not in LEVEL_TO_MAX_BITS:
        raise ValueError(f"Unsupported compression level: {level}")

    max_bits = LEVEL_TO_MAX_BITS[level_key]
    max_dict_size = 1 << max_bits
    orig_len = len(data)

    if orig_len == 0:
        return struct.pack("!BQ", max_bits, 0)

    header = struct.pack("!BQ", max_bits, orig_len)

    dictionary = {bytes([i]): i for i in range(256)}
    next_code = FIRST_FREE_CODE
    bit_width = 9
    code_limit = 1 << bit_width  # 512

    out = bytearray()
    bit_buf = 0
    bit_count = 0

    def emit(code: int, width: int) -> None:
        nonlocal bit_buf, bit_count
        bit_buf = (bit_buf << width) | code
        bit_count += width
        while bit_count >= 8:
            bit_count -= 8
            out.append((bit_buf >> bit_count) & 0xFF)
            bit_buf &= (1 << bit_count) - 1

    w = data[0:1]
    for i in range(1, orig_len):
        c = data[i : i + 1]
        wc = w + c
        if wc in dictionary:
            w = wc
        else:
            emit(dictionary[w], bit_width)

            if next_code < max_dict_size:
                if next_code == code_limit and bit_width < max_bits:
                    bit_width += 1
                    code_limit <<= 1
                dictionary[wc] = next_code
                next_code += 1

            if next_code == max_dict_size:
                # Dictionary is full; signal decoder to reset in sync.
                emit(CLEAR_CODE, bit_width)
                dictionary = {bytes([j]): j for j in range(256)}
                next_code = FIRST_FREE_CODE
                bit_width = 9
                code_limit = 1 << bit_width

            w = c

    emit(dictionary[w], bit_width)

    if bit_count > 0:
        out.append((bit_buf << (8 - bit_count)) & 0xFF)

    return header + bytes(out)


def decompress(payload: bytes) -> bytes:
    """Decompress bytes produced by `lzw.compress`."""
    if len(payload) < 9:
        raise ValueError("Corrupted LZW payload: missing header.")

    max_bits, orig_len = struct.unpack("!BQ", payload[:9])
    if max_bits < 9 or max_bits > 16:
        raise ValueError(f"Corrupted LZW payload: invalid max_bits ({max_bits}).")

    if orig_len == 0:
        if len(payload) != 9:
            raise ValueError("Corrupted LZW payload: unexpected trailing data.")
        return b""

    max_dict_size = 1 << max_bits
    bitstream = payload[9:]
    byte_pos = 0
    bit_buf = 0
    bit_count = 0

    def read_code(width: int) -> int | None:
        nonlocal byte_pos, bit_buf, bit_count
        while bit_count < width:
            if byte_pos >= len(bitstream):
                return None
            bit_buf = (bit_buf << 8) | bitstream[byte_pos]
            byte_pos += 1
            bit_count += 8
        bit_count -= width
        code = (bit_buf >> bit_count) & ((1 << width) - 1)
        bit_buf &= (1 << bit_count) - 1
        return code

    dictionary: dict[int, bytes] = {i: bytes([i]) for i in range(256)}
    next_code = FIRST_FREE_CODE
    bit_width = 9
    code_limit = 1 << bit_width

    first_code = read_code(bit_width)
    if first_code is None or first_code >= 256:
        raise ValueError("Corrupted LZW payload: invalid initial code.")

    prev_entry = dictionary[first_code]
    output = bytearray(prev_entry)

    while len(output) < orig_len:
        code = read_code(bit_width)
        if code is None:
            raise ValueError("Corrupted LZW payload: unexpected end of bitstream.")

        if code == CLEAR_CODE:
            dictionary = {i: bytes([i]) for i in range(256)}
            next_code = FIRST_FREE_CODE
            bit_width = 9
            code_limit = 1 << bit_width

            next_first = read_code(bit_width)
            if next_first is None or next_first >= 256:
                raise ValueError("Corrupted LZW payload: invalid code after reset.")
            prev_entry = dictionary[next_first]
            output.extend(prev_entry)
            continue

        if code in dictionary:
            entry = dictionary[code]
        elif code == next_code:
            # Classic LZW KwKwK edge case.
            entry = prev_entry + prev_entry[0:1]
        else:
            raise ValueError(f"Corrupted LZW payload: unknown code {code}.")

        output.extend(entry)

        if next_code < max_dict_size:
            dictionary[next_code] = prev_entry + entry[0:1]
            next_code += 1
            if next_code == code_limit and bit_width < max_bits:
                bit_width += 1
                code_limit <<= 1

        prev_entry = entry

    if len(output) != orig_len:
        raise ValueError("Corrupted LZW payload: decoded length mismatch.")

    return bytes(output)
