"""Compression orchestration and multi-algorithm comparison."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Callable, List, Optional

from algorithms import ALGORITHMS, VALID_LEVELS, get_algorithm_module
from core.encryption import EncryptionError, encrypt_data
from core.file_format import (
    COMPRESSED_EXTENSION,
    UnsupportedAlgorithmError,
    pack_file,
)
from core.statistics import CompressionStats, build_compression_stats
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


def compress_file(
    input_path: str | Path,
    output_dir: str | Path,
    algorithm_key: str,
    level: str = "medium",
    encrypt: bool = False,
    password: str = "",
    progress_callback: ProgressCallback = None,
) -> CompressionStats:
    """Compress a file using the chosen algorithm, optional encryption, and `.fcu` format."""
    in_path = validate_input_file(input_path)
    out_dir = validate_output_directory(output_dir)

    algo_key = algorithm_key.lower()
    if algo_key not in ALGORITHMS:
        raise UnsupportedAlgorithmError(f"Unsupported compression algorithm: {algorithm_key}")

    level_key = level.lower()
    if level_key not in VALID_LEVELS:
        raise ValueError(f"Unsupported compression level: {level}")

    if encrypt and not password:
        raise EncryptionError("Password must not be empty when encryption is enabled.")

    _notify(progress_callback, 10, f"Reading {in_path.name}...")
    raw_data = read_file_bytes(in_path)
    original_size = len(raw_data)

    algo_info = ALGORITHMS[algo_key]
    algo_module = get_algorithm_module(algo_key)

    _notify(
        progress_callback,
        35,
        f"Compressing with {algo_info['name']} ({level_key.title()})...",
    )
    start_time = time.perf_counter()
    compressed_payload = algo_module.compress(raw_data, level=level_key)

    salt = b""
    nonce = b""
    final_payload = compressed_payload
    if encrypt:
        _notify(progress_callback, 65, "Encrypting compressed data (AES-256-GCM)...")
        salt, nonce, final_payload = encrypt_data(compressed_payload, password)

    _notify(progress_callback, 85, "Packaging .fcu metadata and checksum...")
    packed = pack_file(
        algorithm_key=algo_key,
        level=level_key,
        is_encrypted=encrypt,
        original_size=original_size,
        original_filename=in_path.name,
        original_extension=in_path.suffix,
        payload=final_payload,
        salt=salt,
        nonce=nonce,
    )
    elapsed = time.perf_counter() - start_time

    target_name = f"{in_path.name}{COMPRESSED_EXTENSION}"
    out_path = resolve_unique_output_path(out_dir, target_name)

    _notify(progress_callback, 95, f"Writing {out_path.name}...")
    write_file_bytes(out_path, packed)
    _notify(progress_callback, 100, "Compression complete.")

    return build_compression_stats(
        algorithm_key=algo_key,
        algorithm_name=algo_info["name"],
        level=level_key,
        encrypted=encrypt,
        original_size=original_size,
        compressed_size=len(packed),
        payload_size=len(final_payload),
        compression_time_sec=elapsed,
        output_path=str(out_path),
    )


def compare_algorithms(
    input_path: str | Path,
    level: str = "medium",
    encrypt: bool = False,
    password: str = "",
    progress_callback: ProgressCallback = None,
) -> List[CompressionStats]:
    """Benchmark Huffman, LZW, and Deflate on the same input file in memory."""
    in_path = validate_input_file(input_path)
    level_key = level.lower()
    if level_key not in VALID_LEVELS:
        raise ValueError(f"Unsupported compression level: {level}")

    if encrypt and not password:
        raise EncryptionError("Password must not be empty when encryption is enabled.")

    _notify(progress_callback, 10, f"Reading {in_path.name} for comparison...")
    raw_data = read_file_bytes(in_path)
    original_size = len(raw_data)

    results: List[CompressionStats] = []
    algo_keys = ["huffman", "lzw", "deflate"]

    for idx, algo_key in enumerate(algo_keys):
        algo_info = ALGORITHMS[algo_key]
        algo_module = get_algorithm_module(algo_key)
        pct = 20 + int((idx / len(algo_keys)) * 75)
        _notify(progress_callback, pct, f"Benchmarking {algo_info['name']}...")

        start_time = time.perf_counter()
        compressed_payload = algo_module.compress(raw_data, level=level_key)
        salt = b""
        nonce = b""
        final_payload = compressed_payload
        if encrypt:
            salt, nonce, final_payload = encrypt_data(compressed_payload, password)

        packed = pack_file(
            algorithm_key=algo_key,
            level=level_key,
            is_encrypted=encrypt,
            original_size=original_size,
            original_filename=in_path.name,
            original_extension=in_path.suffix,
            payload=final_payload,
            salt=salt,
            nonce=nonce,
        )
        elapsed = time.perf_counter() - start_time

        results.append(
            build_compression_stats(
                algorithm_key=algo_key,
                algorithm_name=algo_info["name"],
                level=level_key,
                encrypted=encrypt,
                original_size=original_size,
                compressed_size=len(packed),
                payload_size=len(final_payload),
                compression_time_sec=elapsed,
                output_path="",
            )
        )

    _notify(progress_callback, 100, "Algorithm comparison complete.")
    return results
