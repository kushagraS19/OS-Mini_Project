"""Decompression orchestration and `.fcu` metadata inspection."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Callable, Optional

from algorithms import ALGORITHMS, get_algorithm_module
from core.encryption import InvalidPasswordError, decrypt_data
from core.file_format import (
    CorruptedFileError,
    FileHeader,
    inspect_file_bytes,
    unpack_file,
)
from core.statistics import DecompressionStats
from utils.file_handler import (
    read_file_bytes,
    resolve_unique_output_path,
    validate_input_file,
    validate_output_directory,
    write_file_bytes,
)

ProgressCallback = Optional[Callable[[int, str], None]]


def _notify(cb: ProgressCallback, percent: int, message: str) -> None:
    if cb is not None:
        cb(percent, message)


def inspect_compressed_file(input_path: str | Path) -> FileHeader:
    """Read and validate the header of a `.fcu` file without decompressing it."""
    in_path = validate_input_file(input_path)
    raw = read_file_bytes(in_path)
    header, _ = inspect_file_bytes(raw)
    return header


def decompress_file(
    input_path: str | Path,
    output_dir: str | Path,
    password: str = "",
    progress_callback: ProgressCallback = None,
) -> DecompressionStats:
    """Decrypt (if encrypted), decompress, and restore a `.fcu` compressed file."""
    in_path = validate_input_file(input_path)
    out_dir = validate_output_directory(output_dir)

    _notify(progress_callback, 10, f"Reading {in_path.name}...")
    raw_bytes = read_file_bytes(in_path)
    compressed_size = len(raw_bytes)

    _notify(progress_callback, 25, "Verifying .fcu header and CRC32 checksum...")
    header, payload = unpack_file(raw_bytes)

    if header.is_encrypted and not password:
        raise InvalidPasswordError(
            "This file is encrypted. Please enter the password to decompress it."
        )

    algo_info = ALGORITHMS[header.algorithm_key]
    algo_module = get_algorithm_module(header.algorithm_key)

    start_time = time.perf_counter()
    compressed_payload = payload

    if header.is_encrypted:
        _notify(progress_callback, 50, "Decrypting payload (AES-256-GCM)...")
        compressed_payload = decrypt_data(
            ciphertext=payload,
            password=password,
            salt=header.salt,
            nonce=header.nonce,
        )

    _notify(
        progress_callback,
        75,
        f"Decompressing with {algo_info['name']}...",
    )
    try:
        restored_data = algo_module.decompress(compressed_payload)
    except ValueError as exc:
        raise CorruptedFileError(str(exc)) from exc

    if len(restored_data) != header.original_size:
        raise CorruptedFileError(
            f"Restored size mismatch: expected {header.original_size} bytes, "
            f"got {len(restored_data)} bytes."
        )

    elapsed = time.perf_counter() - start_time

    out_path = resolve_unique_output_path(
        out_dir,
        header.original_filename,
        collision_tag="restored",
    )

    _notify(progress_callback, 95, f"Restoring {out_path.name}...")
    write_file_bytes(out_path, restored_data)
    _notify(progress_callback, 100, "Decompression complete.")

    return DecompressionStats(
        algorithm_key=header.algorithm_key,
        algorithm_name=algo_info["name"],
        level=header.level,
        encrypted=header.is_encrypted,
        compressed_size=compressed_size,
        restored_size=len(restored_data),
        decompression_time_sec=elapsed,
        original_filename=header.original_filename,
        output_path=str(out_path),
    )
