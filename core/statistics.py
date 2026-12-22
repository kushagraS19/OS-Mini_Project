"""Compression and decompression statistics data models and formatting helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CompressionStats:
    """Metrics recorded for a single compression operation."""

    algorithm_key: str
    algorithm_name: str
    level: str
    encrypted: bool
    original_size: int
    compressed_size: int
    payload_size: int
    space_saved_bytes: int
    compression_ratio: float
    space_saved_percent: float
    compression_time_sec: float
    output_path: str = ""


@dataclass(frozen=True)
class DecompressionStats:
    """Metrics recorded for a single decompression operation."""

    algorithm_key: str
    algorithm_name: str
    level: str
    encrypted: bool
    compressed_size: int
    restored_size: int
    decompression_time_sec: float
    original_filename: str
    output_path: str = ""


def build_compression_stats(
    algorithm_key: str,
    algorithm_name: str,
    level: str,
    encrypted: bool,
    original_size: int,
    compressed_size: int,
    payload_size: int,
    compression_time_sec: float,
    output_path: str = "",
) -> CompressionStats:
    """Compute derived compression statistics from measured sizes and elapsed time."""
    space_saved_bytes = original_size - compressed_size
    compression_ratio = (
        original_size / compressed_size if compressed_size > 0 else 0.0
    )
    space_saved_percent = (
        (space_saved_bytes / original_size) * 100.0 if original_size > 0 else 0.0
    )

    return CompressionStats(
        algorithm_key=algorithm_key,
        algorithm_name=algorithm_name,
        level=level,
        encrypted=encrypted,
        original_size=original_size,
        compressed_size=compressed_size,
        payload_size=payload_size,
        space_saved_bytes=space_saved_bytes,
        compression_ratio=compression_ratio,
        space_saved_percent=space_saved_percent,
        compression_time_sec=compression_time_sec,
        output_path=output_path,
    )


def format_bytes(num_bytes: int) -> str:
    """Format byte counts into human-readable units plus exact byte count."""
    sign = "-" if num_bytes < 0 else ""
    abs_val = abs(num_bytes)

    if abs_val < 1024:
        return f"{sign}{abs_val} B"

    value = float(abs_val)
    for unit in ("KB", "MB", "GB", "TB"):
        value /= 1024.0
        if value < 1024.0 or unit == "TB":
            return f"{sign}{value:.2f} {unit} ({num_bytes:,} B)"

    return f"{num_bytes:,} B"


def format_duration(seconds: float) -> str:
    """Format elapsed seconds as milliseconds or seconds."""
    if seconds < 1.0:
        return f"{seconds * 1000.0:.2f} ms"
    return f"{seconds:.3f} s"
