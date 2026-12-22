"""Custom `.fcu` compressed file format specification and serialization.

Binary Layout (big-endian / network byte order):
    - Magic bytes        (4B)  : b"FCU1"
    - Format version     (1B)  : uint8 (1)
    - Algorithm ID       (1B)  : uint8 (1=Huffman, 2=LZW, 3=Deflate)
    - Compression level  (1B)  : uint8 (1=Low, 2=Medium, 3=High)
    - Flags              (1B)  : uint8 (bit 0 = 1 if AES-GCM encrypted)
    - Original file size (8B)  : uint64
    - Filename length    (2B)  : uint16
    - Original filename  (var) : UTF-8 encoded filename (including extension)
    - Extension length   (2B)  : uint16
    - Original extension (var) : UTF-8 encoded file extension (e.g. ".txt")
    - [If encrypted]
      - Salt             (16B) : PBKDF2 random salt
      - Nonce            (12B) : AES-GCM random nonce
    - Payload length     (8B)  : uint64
    - Payload CRC32      (4B)  : uint32 checksum of stored payload bytes
    - Payload            (var) : compressed (and optionally encrypted) bytes
"""

from __future__ import annotations

from dataclasses import dataclass
import struct
import zlib

from algorithms import ALGORITHMS, ALGORITHM_ID_TO_KEY
from core.encryption import NONCE_SIZE, SALT_SIZE

MAGIC = b"FCU1"
FORMAT_VERSION = 1
COMPRESSED_EXTENSION = ".fcu"
FLAG_ENCRYPTED = 0x01

LEVEL_TO_ID = {"low": 1, "medium": 2, "high": 3}
ID_TO_LEVEL = {v: k for k, v in LEVEL_TO_ID.items()}

_FIXED_PREFIX_FMT = "!4sBBBBQ"
_FIXED_PREFIX_SIZE = struct.calcsize(_FIXED_PREFIX_FMT)  # 16 bytes
_PAYLOAD_META_FMT = "!QI"
_PAYLOAD_META_SIZE = struct.calcsize(_PAYLOAD_META_FMT)  # 12 bytes


class FileFormatError(Exception):
    """Base exception for custom compressed file format errors."""


class CorruptedFileError(FileFormatError):
    """Raised when the compressed file header or payload fails integrity checks."""


class UnsupportedAlgorithmError(FileFormatError):
    """Raised when the file specifies an unknown or unsupported algorithm ID."""


@dataclass(frozen=True)
class FileHeader:
    """Metadata extracted from a `.fcu` compressed file."""

    version: int
    algorithm_key: str
    level: str
    is_encrypted: bool
    original_size: int
    original_filename: str
    original_extension: str
    salt: bytes
    nonce: bytes
    payload_size: int
    payload_crc32: int


def pack_file(
    algorithm_key: str,
    level: str,
    is_encrypted: bool,
    original_size: int,
    original_filename: str,
    original_extension: str,
    payload: bytes,
    salt: bytes = b"",
    nonce: bytes = b"",
) -> bytes:
    """Serialize metadata header and payload into `.fcu` binary format."""
    algo_key = algorithm_key.lower()
    if algo_key not in ALGORITHMS:
        raise UnsupportedAlgorithmError(f"Unsupported algorithm: {algorithm_key}")

    level_key = level.lower()
    if level_key not in LEVEL_TO_ID:
        raise ValueError(f"Unsupported compression level: {level}")

    name_bytes = original_filename.encode("utf-8")
    ext_bytes = original_extension.encode("utf-8")
    if len(name_bytes) > 65535 or len(ext_bytes) > 65535:
        raise ValueError("Original filename or extension is too long for header.")

    if is_encrypted:
        if len(salt) != SALT_SIZE or len(nonce) != NONCE_SIZE:
            raise ValueError("Valid salt and nonce are required for encrypted files.")
    else:
        salt = b""
        nonce = b""

    flags = FLAG_ENCRYPTED if is_encrypted else 0
    algo_id = ALGORITHMS[algo_key]["id"]
    level_id = LEVEL_TO_ID[level_key]
    payload_crc32 = zlib.crc32(payload) & 0xFFFFFFFF

    buf = bytearray()
    buf.extend(
        struct.pack(
            _FIXED_PREFIX_FMT,
            MAGIC,
            FORMAT_VERSION,
            algo_id,
            level_id,
            flags,
            original_size,
        )
    )
    buf.extend(struct.pack("!H", len(name_bytes)))
    buf.extend(name_bytes)
    buf.extend(struct.pack("!H", len(ext_bytes)))
    buf.extend(ext_bytes)
    if is_encrypted:
        buf.extend(salt)
        buf.extend(nonce)
    buf.extend(struct.pack(_PAYLOAD_META_FMT, len(payload), payload_crc32))
    buf.extend(payload)
    return bytes(buf)


def inspect_file_bytes(raw: bytes) -> tuple[FileHeader, int]:
    """Parse the `.fcu` header without decrypting or decompressing the payload.

    Returns:
        (FileHeader, payload_start_offset)
    """
    if len(raw) < _FIXED_PREFIX_SIZE:
        raise CorruptedFileError("File is too small to be a valid .fcu archive.")

    magic, version, algo_id, level_id, flags, original_size = struct.unpack(
        _FIXED_PREFIX_FMT, raw[:_FIXED_PREFIX_SIZE]
    )
    if magic != MAGIC:
        raise CorruptedFileError(
            "Invalid file format: missing FCU1 signature (not a valid .fcu file)."
        )
    if version != FORMAT_VERSION:
        raise CorruptedFileError(f"Unsupported .fcu format version: {version}")

    if algo_id not in ALGORITHM_ID_TO_KEY:
        raise UnsupportedAlgorithmError(
            f"Unsupported compression algorithm ID ({algo_id}) in file header."
        )
    if level_id not in ID_TO_LEVEL:
        raise CorruptedFileError(f"Invalid compression level ID ({level_id}) in header.")

    offset = _FIXED_PREFIX_SIZE

    if len(raw) < offset + 2:
        raise CorruptedFileError("Corrupted header: missing filename length.")
    (name_len,) = struct.unpack("!H", raw[offset : offset + 2])
    offset += 2

    if len(raw) < offset + name_len:
        raise CorruptedFileError("Corrupted header: truncated original filename.")
    try:
        original_filename = raw[offset : offset + name_len].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CorruptedFileError("Corrupted header: invalid filename encoding.") from exc
    offset += name_len

    if len(raw) < offset + 2:
        raise CorruptedFileError("Corrupted header: missing extension length.")
    (ext_len,) = struct.unpack("!H", raw[offset : offset + 2])
    offset += 2

    if len(raw) < offset + ext_len:
        raise CorruptedFileError("Corrupted header: truncated original extension.")
    try:
        original_extension = raw[offset : offset + ext_len].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CorruptedFileError("Corrupted header: invalid extension encoding.") from exc
    offset += ext_len

    is_encrypted = bool(flags & FLAG_ENCRYPTED)
    if is_encrypted:
        if len(raw) < offset + SALT_SIZE + NONCE_SIZE:
            raise CorruptedFileError("Corrupted header: truncated encryption metadata.")
        salt = raw[offset : offset + SALT_SIZE]
        offset += SALT_SIZE
        nonce = raw[offset : offset + NONCE_SIZE]
        offset += NONCE_SIZE
    else:
        salt = b""
        nonce = b""

    if len(raw) < offset + _PAYLOAD_META_SIZE:
        raise CorruptedFileError("Corrupted header: truncated payload metadata.")
    payload_size, payload_crc32 = struct.unpack(
        _PAYLOAD_META_FMT, raw[offset : offset + _PAYLOAD_META_SIZE]
    )
    offset += _PAYLOAD_META_SIZE

    header = FileHeader(
        version=version,
        algorithm_key=ALGORITHM_ID_TO_KEY[algo_id],
        level=ID_TO_LEVEL[level_id],
        is_encrypted=is_encrypted,
        original_size=original_size,
        original_filename=original_filename,
        original_extension=original_extension,
        salt=salt,
        nonce=nonce,
        payload_size=payload_size,
        payload_crc32=payload_crc32,
    )
    return header, offset


def unpack_file(raw: bytes) -> tuple[FileHeader, bytes]:
    """Parse and integrity-verify a `.fcu` compressed file."""
    header, payload_offset = inspect_file_bytes(raw)
    remaining = len(raw) - payload_offset

    if remaining != header.payload_size:
        raise CorruptedFileError(
            f"Compressed file size mismatch: expected {header.payload_size} payload bytes, "
            f"found {remaining} bytes."
        )

    payload = raw[payload_offset:]
    actual_crc32 = zlib.crc32(payload) & 0xFFFFFFFF
    if actual_crc32 != header.payload_crc32:
        raise CorruptedFileError(
            "Compressed file checksum mismatch: the file appears to be corrupted."
        )

    return header, payload
