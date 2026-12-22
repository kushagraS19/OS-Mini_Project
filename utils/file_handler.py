"""Safe filesystem path validation and non-destructive file I/O utilities."""

from __future__ import annotations

from pathlib import Path


class FileHandlerError(Exception):
    """Base exception for file I/O and path validation errors."""


class FileNotFoundCustomError(FileHandlerError):
    """Raised when the specified input file does not exist."""


class InvalidPathError(FileHandlerError):
    """Raised when an input or output path is invalid or inaccessible."""


def validate_input_file(file_path: str | Path) -> Path:
    """Validate that `file_path` points to an existing regular file."""
    if not file_path or not str(file_path).strip():
        raise InvalidPathError("Please select an input file.")

    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundCustomError(f"Input file not found: {path}")
    if not path.is_file():
        raise InvalidPathError(f"Input path is not a regular file: {path}")
    return path


def validate_output_directory(output_dir: str | Path) -> Path:
    """Validate that `output_dir` exists and is a writable directory."""
    if not output_dir or not str(output_dir).strip():
        raise InvalidPathError("Please select an output directory.")

    path = Path(output_dir)
    if not path.exists():
        raise InvalidPathError(f"Output directory does not exist: {path}")
    if not path.is_dir():
        raise InvalidPathError(f"Output path is not a directory: {path}")

    # Verify write permission without leaving temp artifacts behind.
    probe = path / ".fcu_write_test.tmp"
    counter = 0
    while probe.exists():
        counter += 1
        probe = path / f".fcu_write_test_{counter}.tmp"
    try:
        probe.write_bytes(b"")
        probe.unlink()
    except OSError as exc:
        raise InvalidPathError(f"Output directory is not writable: {path} ({exc})") from exc

    return path


def sanitize_filename(filename: str) -> str:
    """Strip any directory traversal components from a stored filename."""
    cleaned = Path(filename).name.strip()
    if not cleaned or cleaned in (".", ".."):
        return "restored_file"
    return cleaned


def resolve_unique_output_path(
    directory: Path,
    filename: str,
    collision_tag: str = "",
) -> Path:
    """Return a non-colliding path inside `directory` so existing files are never overwritten."""
    safe_name = sanitize_filename(filename)
    candidate = directory / safe_name
    if not candidate.exists():
        return candidate

    path_obj = Path(safe_name)
    if safe_name.lower().endswith(".fcu"):
        stem = safe_name[:-4]
        ext = safe_name[-4:]
    else:
        stem = path_obj.stem
        ext = path_obj.suffix

    if collision_tag:
        tagged = directory / f"{stem} ({collision_tag}){ext}"
        if not tagged.exists():
            return tagged
        index = 2
        while True:
            numbered = directory / f"{stem} ({collision_tag} {index}){ext}"
            if not numbered.exists():
                return numbered
            index += 1

    index = 1
    while True:
        numbered = directory / f"{stem} ({index}){ext}"
        if not numbered.exists():
            return numbered
        index += 1


def read_file_bytes(path: Path) -> bytes:
    """Read all bytes from a validated file path."""
    try:
        return path.read_bytes()
    except OSError as exc:
        raise FileHandlerError(f"Failed to read file '{path}': {exc}") from exc


def write_file_bytes(path: Path, data: bytes) -> None:
    """Write bytes to `path` safely."""
    try:
        path.write_bytes(data)
    except OSError as exc:
        raise FileHandlerError(f"Failed to write file '{path}': {exc}") from exc
