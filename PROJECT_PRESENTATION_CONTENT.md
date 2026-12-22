# File Compression and Decompression Utility — Presentation & Technical Documentation

> **Document Purpose:** Comprehensive technical reference and slide-by-slide presentation guide extracted directly from the inspected source code, tests, and observed execution results of the **File Compression Utility** project (`d:\Kushagra\College\OS-Project`).

---

## 1. Project Overview

### Project Title
**File Compression Utility** (College Operating Systems Project)

### Introduction
The **File Compression Utility** is a Python-based desktop application with a Tkinter graphical user interface (GUI) that compresses, decompresses, optionally encrypts, and benchmarks files of any format. It demonstrates core Operating Systems and Computer Science concepts—file-system I/O, binary container metadata, multithreaded GUI responsiveness, lossless data compression (both from-scratch implementations and standard library wrappers), and authenticated encryption.

### Problem Statement
Users frequently need to store and share files efficiently while protecting sensitive data. Standard built-in OS tools typically hide algorithmic trade-offs behind a single "zip" option, provide limited insight into how compression behaves on different file types (e.g., text vs. already-compressed images or random binaries), and do not compare algorithms side-by-side or preserve custom metadata with authenticated encryption in a transparent educational tool.

### Objectives
1. Implement **three lossless compression algorithms**: **Huffman Coding** (from scratch), **LZW** (from scratch), and **Deflate** (using Python's built-in `zlib`).
2. Design a **custom binary archive format (`.fcu`)** that preserves the algorithm ID, compression level, original filename, original extension, original size, encryption parameters, and a CRC32 payload checksum.
3. Provide **three compression levels** (`low`, `medium`, `high`) where supported, and accurately document how each algorithm responds to them.
4. Integrate **optional password-based authenticated encryption** (AES-256-GCM with PBKDF2-HMAC-SHA256) applied *after* compression.
5. Measure and display **compression/decompression statistics** and a **side-by-side algorithm comparison** (table + bar chart).
6. Guarantee **non-destructive file operations** so original files are never overwritten.

### Motivation Behind the Project
- **Academic Alignment:** Bridges Operating Systems theory (file management, buffering/I/O, non-blocking worker threads, security) with practical data structures (`heapq`, binary trees, prefix tables, hash dictionaries).
- **Transparency:** Unlike black-box archivers, users can directly observe why Huffman works on skewed byte distributions, why LZW excels on repetitive patterns, why Deflate outperforms both on text/CSV, and why high-entropy files (random binary or pre-compressed PNGs) cannot be compressed further.

### Scope of the Project
- **In Scope (Implemented):** Single-file compression and decompression for any file type (TXT, PDF, DOCX, PNG, JPG, CSV, ZIP, binary, empty, Unicode), custom `.fcu` format, three algorithms, three compression levels, AES-256-GCM encryption, real-time statistics, in-memory 3-algorithm comparison with chart, and unit/integration tests.
- **Out of Scope (Not Implemented):** Multi-file batch selection, recursive folder archiving, streaming chunked compression for multi-GB files, and standalone compiled installers.

### Key Features
- Huffman Coding and LZW implemented completely from scratch alongside `zlib` Deflate.
- Self-describing `.fcu` binary container preserving original filename and extension.
- Optional AES-256-GCM encryption with unique random 16-byte salt and 12-byte nonce per file.
- Non-blocking Tkinter GUI with background threads, progress bar, `.fcu` header preview, statistics dashboard, and visual algorithm comparison.
- Safe path resolution preventing accidental overwriting of source or existing files.

### Real-World Applications
- Reducing disk storage usage and network bandwidth during file transfers.
- Securely packaging and transmitting confidential documents (reports, CSV datasets, logs).
- Benchmarking compression suitability before choosing an archiving strategy for different file workloads.
- Educational demonstration of lossless compression and OS file handling.

---

## 2. Technologies Used

Only technologies actually present in the workspace are listed below:

| Category | Technology / Library | Version / Source | Purpose in Project |
|---|---|---|---|
| **Programming Language** | Python | Python 3.13.3 (Standard 3.10+ compatible) | Core language for algorithms, orchestration, encryption, GUI, and tests. |
| **GUI Framework** | `tkinter` & `tkinter.ttk` | Python Standard Library | Cross-platform desktop UI: tabs (`Notebook`), file/folder dialogs, `Treeview` table, `Canvas` bar chart, `Progressbar`. |
| **Deflate Compression** | `zlib` | Python Standard Library | Implements Deflate compression (`zlib.compress`) and decompression (`zlib.decompress`), plus `zlib.crc32` for `.fcu` payload integrity verification. |
| **Authenticated Encryption** | `cryptography` (`AESGCM`, `PBKDF2HMAC`) | `cryptography>=41.0.0` (tested on `48.0.0`) | Derives 256-bit keys via PBKDF2-HMAC-SHA256 and encrypts/authenticates payloads using AES-256-GCM. |
| **Data Structures & Binary Packing** | `heapq`, `collections.Counter`, `struct`, `dataclasses` | Python Standard Library | Min-heap for Huffman tree construction, byte frequency counting, big-endian binary header serialization (`struct.pack`/`unpack`), and typed stats/header models. |
| **Filesystem & Concurrency** | `pathlib`, `os`, `threading`, `time` | Python Standard Library | Safe path manipulation (`Path`), cryptographically random bytes (`os.urandom`), background GUI workers (`threading.Thread`), and high-resolution timing (`time.perf_counter`). |
| **Testing Framework** | `unittest`, `tempfile` | Python Standard Library | Automated unit and integration test suite (`tests/test_compression_utility.py`). |
| **Development Environment** | Windows OS, PowerShell, Python 3.13.3 | Local workspace (`d:\Kushagra\College\OS-Project`) | Development, GUI execution (`python main.py`), and test execution (`python -m unittest`). |

---

## 3. System Architecture

### Overall System Architecture
The project follows a **modular layered architecture** separating presentation, orchestration, core services, compression algorithms, and filesystem utilities:

1. **Entry Layer (`main.py`)**: Launches `gui.app.run_app()`.
2. **Presentation Layer (`gui/app.py`)**: `FileCompressionApp` manages Tkinter widgets, validates form inputs, spawns background worker threads (`_run_in_background`), receives progress updates safely via `root.after(0, ...)`, and displays statistics and comparison charts.
3. **Orchestration Layer (`core/compressor.py`, `core/decompressor.py`)**: Coordinates file reading, compression/decompression, encryption/decryption, `.fcu` header packing/unpacking, timing, and progress callbacks.
4. **Core Services Layer (`core/file_format.py`, `core/encryption.py`, `core/statistics.py`)**: Handles `.fcu` binary serialization/CRC32 validation, PBKDF2 + AES-GCM cryptography, and statistical calculations.
5. **Algorithm Layer (`algorithms/__init__.py`, `huffman.py`, `lzw.py`, `deflate.py`)**: Provides a uniform `compress(data, level)` and `decompress(payload)` interface across all three algorithms.
6. **Utility Layer (`utils/file_handler.py`)**: Validates input files and output directories, sanitizes restored filenames, and guarantees unique non-overwriting output paths.

### Architecture Diagram

```mermaid
flowchart TB
    User["User (Desktop GUI)"] --> GUI["gui/app.py (FileCompressionApp)"]
    Main["main.py"] --> GUI

    GUI -->|Background Thread| Comp["core/compressor.py<br/>compress_file / compare_algorithms"]
    GUI -->|Background Thread| Decomp["core/decompressor.py<br/>decompress_file / inspect_compressed_file"]

    Comp --> FH["utils/file_handler.py<br/>validate & resolve unique paths"]
    Decomp --> FH

    Comp --> AlgoReg["algorithms/__init__.py<br/>get_algorithm_module"]
    Decomp --> AlgoReg

    AlgoReg --> Huff["algorithms/huffman.py"]
    AlgoReg --> LZW["algorithms/lzw.py"]
    AlgoReg --> Defl["algorithms/deflate.py (zlib)"]

    Comp --> Enc["core/encryption.py<br/>PBKDF2 + AES-256-GCM"]
    Decomp --> Enc

    Comp --> Fmt["core/file_format.py<br/>.fcu pack & CRC32"]
    Decomp --> Fmt

    Comp --> Stats["core/statistics.py<br/>CompressionStats"]
    Decomp --> Stats
    Stats --> GUI
```

### Data Flow: File Selection to Compression (`compress_file`)
1. User selects an input file (`_on_select_file`) and output directory (`_on_select_output_dir`), algorithm, compression level, and optional encryption password.
2. `compress_file` validates the input file (`validate_input_file`) and writable output directory (`validate_output_directory`), and ensures a non-empty password if encryption is enabled.
3. `read_file_bytes` reads raw file bytes into memory.
4. Selected algorithm module (`huffman`, `lzw`, or `deflate`) compresses raw bytes using `algo_module.compress(raw_data, level=level_key)`.
5. If encryption is enabled, `encrypt_data` generates a fresh 16-byte `salt` and 12-byte `nonce`, derives a 256-bit key via PBKDF2, and encrypts the compressed payload with AES-256-GCM.
6. `pack_file` prepends the `FCU1` metadata header (algorithm ID, level ID, flags, original size, original filename, original extension, optional salt/nonce, payload size, and CRC32 checksum).
7. `resolve_unique_output_path` generates `<filename>.fcu` (or `<filename> (N).fcu` if a file already exists), `write_file_bytes` writes the archive, and `build_compression_stats` returns metrics to the GUI.

### Data Flow: Decompression (`decompress_file`)
1. User selects a `.fcu` file; `_inspect_if_archive` calls `inspect_compressed_file` to preview original filename, algorithm, level, and encryption status (auto-checking the encryption checkbox if encrypted).
2. `decompress_file` validates input file and output directory and reads raw `.fcu` bytes.
3. `unpack_file` calls `inspect_file_bytes` to parse metadata, checks that remaining bytes match `payload_size`, and verifies `zlib.crc32(payload) == header.payload_crc32`.
4. If `header.is_encrypted` is `True`, `decrypt_data` derives the key from the user's password and header `salt` and verifies/decrypts the ciphertext with `nonce` using AES-256-GCM.
5. `algo_module.decompress(compressed_payload)` restores the original bytes.
6. Length check confirms `len(restored_data) == header.original_size`.
7. `resolve_unique_output_path(..., collision_tag="restored")` prevents overwriting existing files, writes the restored file with its original filename and extension, and returns `DecompressionStats`.

---

## 4. Compression Algorithms

### 4.1 Huffman Coding (`algorithms/huffman.py`)
- **What it is:** A lossless entropy encoding algorithm that assigns shorter bit codes to frequently occurring bytes and longer bit codes to rare bytes using a prefix-free binary tree.
- **How it works:** Builds a minimum-weight binary tree from exact symbol frequencies (`0–255`), ensuring no code is a prefix of another code so the bitstream is uniquely decodable.
- **Implementation in this project:**
  - Uses `_HuffmanNode` (`__slots__ = ("freq", "symbol", "left", "right")`), `collections.Counter`, and `heapq`.
  - `_build_huffman_tree` sorts `(symbol, count)` pairs by byte value and uses a monotonic tie-breaker `uid` so compressor and decompressor construct the exact same tree deterministically.
  - `_build_code_table` performs an iterative DFS to map each byte to `(code_int, bit_length)`. Handles single-unique-byte files by assigning a 1-bit code `(0, 1)`.
  - **Compression levels:** Validated (`low`, `medium`, `high`), but all three produce identical output because standard single-symbol Huffman coding already yields optimal prefix codes for the input's exact byte frequencies.
- **Compression Steps (`huffman.compress`):**
  1. Handle empty input (`orig_len == 0`) by returning 8 zero bytes (`!Q`).
  2. Count byte frequencies with `Counter(data)` and sort by byte value.
  3. Build the Huffman tree (`_build_huffman_tree`) and code table (`_build_code_table`).
  4. Write payload header: `orig_len` (`!Q`, 8B) + `num_unique` (`!H`, 2B) + `(symbol, count)` table (`!BQ`, 9B per unique symbol).
  5. Pack bit codes MSB-first using an integer bit accumulator (`bit_buf`, `bit_count`), padding the final byte with zero bits if needed.
- **Decompression Steps (`huffman.decompress`):**
  1. Unpack `orig_len` (return `b""` if `0`), `num_unique`, and the `(symbol, count)` table; validate `sum(counts) == orig_len`.
  2. If `num_unique == 1`, verify bitstream length and return `bytes([symbol]) * orig_len`.
  3. Rebuild the identical Huffman tree and traverse bits MSB-first (`0` → `left`, `1` → `right`), emitting a byte at each leaf until `len(output) == orig_len`.

### 4.2 LZW — Lempel-Ziv-Welch (`algorithms/lzw.py`)
- **What it is:** A dictionary-based lossless compression algorithm that replaces repeating multi-byte sequences with integer codes learned dynamically from the input stream.
- **How it works:** Initializes a dictionary with all 256 single-byte values (`0..255`) and scans input greedily for the longest phrase `w` already in the dictionary. When `w + c` is unseen, it emits the code for `w`, adds `w + c` to the dictionary, and continues from `c`. The decoder reconstructs the exact same dictionary on the fly without needing the dictionary stored in the file.
- **Implementation details in this project:**
  - Reserves code `256` as `CLEAR_CODE` and starts new phrase codes at `FIRST_FREE_CODE = 257`.
  - Uses **variable-width bit packing** starting at 9 bits (`code_limit = 512`), increasing bit width (`10, 11, ..., max_bits`) in lockstep between encoder and decoder.
  - **Compression levels (`LEVEL_TO_MAX_BITS`):**
    - `low`: `max_bits = 12` (up to `4,096` dictionary entries) — faster, smaller memory, resets more frequently.
    - `medium`: `max_bits = 14` (up to `16,384` dictionary entries) — balanced.
    - `high`: `max_bits = 16` (up to `65,536` dictionary entries) — captures longer patterns on larger files.
  - When `next_code == max_dict_size`, the encoder emits `CLEAR_CODE` and resets its dictionary; the decoder detects `CLEAR_CODE` and resets in sync.
  - Payload header stores `max_bits` (`!B`, 1B) and `orig_len` (`!Q`, 8B).
  - Handles the classic **`KwKwK` edge case** (`elif code == next_code: entry = prev_entry + prev_entry[0:1]`) during decoding.

### 4.3 Deflate (`algorithms/deflate.py`)
- **What it is:** A hybrid lossless compression algorithm combining **LZ77** (sliding-window duplicate string elimination) and **Huffman coding** (entropy encoding of literals, match lengths, and distances).
- **How it works:** First finds repeated byte sequences within a sliding window and replaces them with `(distance, length)` back-references, then applies Huffman coding to compress the resulting symbols and references.
- **How `zlib` is used in this project:**
  - `deflate.compress(data, level)` maps `"low" -> 1`, `"medium" -> 6`, `"high" -> 9` (`LEVEL_TO_ZLIB`) and calls `zlib.compress(data, level=...)`.
  - `deflate.decompress(payload)` calls `zlib.decompress(payload)` and wraps `zlib.error` into a clear `ValueError` for corrupted payloads.

### Algorithm Comparison Table

| Algorithm | Compression Technique | Advantages | Limitations | Implementation in This Project |
|---|---|---|---|---|
| **Huffman Coding** | Statistical / Entropy coding (variable-length prefix codes from byte frequencies) | Simple, deterministic, optimal for single-symbol probabilities; fast decoding structure | Stores frequency table overhead (up to ~2.3 KB for 256 symbols); cannot exploit multi-byte patterns or repetitions; no speed/ratio level knob | From scratch in `algorithms/huffman.py` using `heapq`, `Counter`, `_HuffmanNode`, MSB bit packing |
| **LZW** | Dictionary-based coding (dynamic phrase table learned during single pass) | Does not store dictionary in file; adapts well to repeating strings/patterns; supports dictionary-size levels | Dictionary growth consumes RAM; expands high-entropy/random data due to 9–16 bit codes; slower in pure Python on large files | From scratch in `algorithms/lzw.py` with 9-to-`max_bits` (`12`/`14`/`16`) packing, `CLEAR_CODE = 256`, `KwKwK` handling |
| **Deflate (`zlib`)** | Hybrid dictionary + entropy coding (LZ77 sliding window + Huffman coding) | Consistently highest compression ratio and fastest C-backed execution; built-in Adler-32 stream check; supports levels 1/6/9 | Slightly more complex conceptual model; uses C library (`zlib`) rather than pure-Python implementation | Standard library `zlib` wrapper in `algorithms/deflate.py` (`level=1, 6, 9`) |

---

## 5. Encryption and Security

### Encryption & Key Derivation Methods
- **Symmetric Cipher:** **AES-256-GCM** (Galois/Counter Mode) via `cryptography.hazmat.primitives.ciphers.aead.AESGCM`. Provides both **confidentiality** and **authenticity/integrity** via a 16-byte authentication tag.
- **Key Derivation Function (KDF):** **PBKDF2-HMAC-SHA256** (`PBKDF2HMAC` in `core/encryption.py`) with `PBKDF2_ITERATIONS = 200_000` and `KEY_SIZE = 32` bytes (256 bits).

### Security Workflow: Compress First, Encrypt Afterward
In `core/compressor.py` (`compress_file`):
1. **Compress first:** Raw bytes are compressed (`algo_module.compress(...)`) *before* encryption. This is critical because encrypted ciphertext is pseudo-random (maximum entropy) and cannot be compressed afterward.
2. **Encrypt afterward:** If `encrypt=True`:
   - `encrypt_data` validates that the password is non-empty (`EncryptionError` otherwise).
   - Generates a unique random **16-byte `salt`** (`os.urandom(16)`) and **12-byte `nonce`** (`os.urandom(12)`) for every encrypted file.
   - Derives a 256-bit key (`derive_key(password, salt)`) using PBKDF2-HMAC-SHA256.
   - Encrypts the compressed payload with `AESGCM(key).encrypt(nonce, plaintext, associated_data=None)`.
3. **Header Storage:** `pack_file` sets `FLAG_ENCRYPTED = 0x01`, stores `salt` (16B) and `nonce` (12B) in the `.fcu` header, and computes a `CRC32` checksum over the stored (encrypted) payload.

### Decryption, Password Verification & Error Handling
In `core/decompressor.py` (`decompress_file`) and `core/encryption.py` (`decrypt_data`):
1. `unpack_file` first checks the `FCU1` magic signature, format version (`1`), valid algorithm ID (`UnsupportedAlgorithmError` if unknown), payload length match, and `CRC32` checksum (`CorruptedFileError` on mismatch).
2. If `header.is_encrypted` is `True` and password is empty, `InvalidPasswordError` is raised immediately.
3. `decrypt_data` re-derives the 256-bit key from the user's password and the header's stored `salt`, then calls `AESGCM(key).decrypt(nonce, ciphertext, None)`.
4. **Password Verification:** AES-GCM verifies its authentication tag during decryption. If the password is wrong (wrong derived key) or ciphertext was modified, `cryptography.exceptions.InvalidTag` is caught and converted into a user-friendly `InvalidPasswordError("Incorrect password or the encrypted file has been tampered with.")`.
5. After decryption, the decompressed payload length is verified against `header.original_size` before writing the restored file.

---

## 6. Application Features

| Feature | Status | Purpose | Implementation Details |
|---|---|---|---|
| **File Selection** | Implemented | Select any input file (or `.fcu` archive) and inspect metadata | `_on_select_file` (`gui/app.py`) uses `filedialog.askopenfilename`, shows filename & `format_bytes(size)`, and calls `_inspect_if_archive` for `.fcu` files. |
| **File Compression** | Implemented | Compress selected file into `.fcu` format | `compress_file` (`core/compressor.py`) + `_on_compress_clicked` running in a background `threading.Thread`. |
| **File Decompression** | Implemented | Restore original file, filename, and extension from `.fcu` | `decompress_file` (`core/decompressor.py`) + `_on_decompress_clicked`; resolves filename collisions with `collision_tag="restored"`. |
| **Multiple Compression Levels** | Implemented | Balance processing speed vs. compression ratio | Radio buttons (`low`, `medium`, `high`) in `gui/app.py`; mapped in `algorithms/lzw.py` (`12`/`14`/`16` bits) and `algorithms/deflate.py` (`zlib` `1`/`6`/`9`), with honest UI note for Huffman. |
| **Password-Based Encryption** | Implemented | Protect compressed archives confidentially | Checkbox + masked password entry + "Show password" toggle in `gui/app.py`; `encrypt_data` / `decrypt_data` in `core/encryption.py`. |
| **Universal File Format Support** | Implemented | Handle text, documents, images, archives, and arbitrary binary files | All algorithms process raw `bytes` (`Path.read_bytes()`), preserving original filename and extension in `.fcu` UTF-8 metadata fields. |
| **Output Directory Selection** | Implemented | Choose destination folder without touching source files | `_on_select_output_dir` defaults to source parent folder; `validate_output_directory` verifies directory existence and write permissions; `Open Output Folder` button opens folder in OS explorer. |
| **Progress Indicator** | Implemented | Keep UI responsive and show live stage progress | `ttk.Progressbar` + `status_var` updated asynchronously via `progress_callback` and `root.after(0, ...)`. |
| **Compression Statistics** | Implemented | Display quantitative results after every operation | `CompressionStats` / `DecompressionStats` (`core/statistics.py`) shown in **Results & Statistics** card (sizes, space saved bytes & %, ratio, elapsed time, output path). |
| **Algorithm Comparison** | Implemented | Benchmark Huffman, LZW, and Deflate on the same file | `compare_algorithms` (`core/compressor.py`) + **Algorithm Comparison** tab (`ttk.Treeview` + `tk.Canvas` horizontal bar chart highlighting smallest and fastest). |
| **Batch / Folder Compression** | Not Implemented | Compress multiple files or directories at once | Planned as future scope only; current UI/core handles one file per operation. |
| **Streaming Chunked I/O** | Not Implemented | Process huge multi-GB files with low RAM | Currently reads full file into memory via `Path.read_bytes()`. |

---

## 7. Performance Analysis

### Note on Test Suite vs. Measured Benchmarks
The automated test suite (`tests/test_compression_utility.py`) focuses on functional correctness, byte-for-byte restoration, metadata integrity, and error handling rather than logging numerical benchmark tables to disk.

To provide exact, non-invented metrics for presentation slides, the actual project functions (`core.compressor.compress_file` and `core.decompressor.decompress_file`) were executed directly in this workspace environment (Python 3.13.3 on Windows) across seven representative test files at `medium` level (unencrypted), and across levels/encryption on `large_notes.txt`. *(Note: Absolute timings in milliseconds depend on CPU load and hardware.)*

### Table 1: Three-Algorithm Comparison Across File Types (`level="medium"`, Unencrypted)

| Input File | Algorithm | Original Size | Compressed `.fcu` Size | Compression Ratio | Space Saved (%) | Compression Time | Decompression Time |
|---|---|---:|---:|---:|---:|---:|---:|
| `small.txt` (25 B) | Huffman | 25 B | 240 B | 0.10 : 1 | -860.00% | 0.20 ms | 0.10 ms |
| `small.txt` (25 B) | LZW | 25 B | 83 B | 0.30 : 1 | -232.00% | 0.27 ms | 0.14 ms |
| `small.txt` (25 B) | Deflate | 25 B | 78 B | 0.32 : 1 | -212.00% | 0.11 ms | 0.06 ms |
| `large_notes.txt` (~242 KB) | Huffman | 247,500 B | 142,849 B | 1.73 : 1 | 42.28% | 84.28 ms | 154.31 ms |
| `large_notes.txt` (~242 KB) | LZW | 247,500 B | 10,506 B | 23.56 : 1 | 95.76% | 85.90 ms | 10.30 ms |
| `large_notes.txt` (~242 KB) | Deflate | 247,500 B | 1,000 B | 247.50 : 1 | 99.60% | 1.75 ms | 0.69 ms |
| `metrics.csv` (3.5 KB) | Huffman | 3,500 B | 2,302 B | 1.52 : 1 | 34.23% | 1.04 ms | 2.61 ms |
| `metrics.csv` (3.5 KB) | LZW | 3,500 B | 848 B | 4.13 : 1 | 75.77% | 1.96 ms | 0.66 ms |
| `metrics.csv` (3.5 KB) | Deflate | 3,500 B | 144 B | 24.31 : 1 | 95.89% | 0.14 ms | 0.02 ms |
| `document.pdf` (224 B) | Huffman | 224 B | 647 B | 0.35 : 1 | -188.84% | 0.25 ms | 0.24 ms |
| `document.pdf` (224 B) | LZW | 224 B | 232 B | 0.97 : 1 | -3.57% | 0.25 ms | 0.22 ms |
| `document.pdf` (224 B) | Deflate | 224 B | 201 B | 1.11 : 1 | 10.27% | 0.08 ms | 0.01 ms |
| `pixel.png` (69 B, pre-compressed) | Huffman | 69 B | 435 B | 0.16 : 1 | -530.43% | 0.17 ms | 0.12 ms |
| `pixel.png` (69 B, pre-compressed) | LZW | 69 B | 119 B | 0.58 : 1 | -72.46% | 0.13 ms | 0.10 ms |
| `pixel.png` (69 B, pre-compressed) | Deflate | 69 B | 115 B | 0.60 : 1 | -66.67% | 0.06 ms | 0.02 ms |
| `firmware.bin` (8 KB random) | Huffman | 8,192 B | 10,551 B | 0.78 : 1 | -28.80% | 4.41 ms | 12.54 ms |
| `firmware.bin` (8 KB random) | LZW | 8,192 B | 11,840 B | 0.69 : 1 | -44.53% | 9.32 ms | 11.23 ms |
| `firmware.bin` (8 KB random) | Deflate | 8,192 B | 8,251 B | 0.99 : 1 | -0.72% | 0.29 ms | 0.03 ms |
| `empty.txt` (0 B) | Huffman | 0 B | 53 B | 0.00 : 1 | 0.00% | 0.14 ms | 0.01 ms |
| `empty.txt` (0 B) | LZW | 0 B | 54 B | 0.00 : 1 | 0.00% | 0.02 ms | 0.01 ms |
| `empty.txt` (0 B) | Deflate | 0 B | 53 B | 0.00 : 1 | 0.00% | 0.06 ms | 0.01 ms |

### Table 2: Effect of Compression Levels & Encryption on `large_notes.txt` (247,500 B)

| Mode / Algorithm | Level | Compressed Size | Compression Time | Decompression Time | Observation |
|---|---|---:|---:|---:|---|
| Huffman (Unencrypted) | Low / Med / High | 142,849 B | 72.30–79.88 ms | 153.60–199.66 ms | Identical output size across all 3 levels. |
| LZW (Unencrypted) | Low (12-bit) | 18,607 B | 61.14 ms | 18.70 ms | Smaller 4,096-entry dictionary resets more often → larger file. |
| LZW (Unencrypted) | Medium (14-bit) | 10,506 B | 65.54 ms | 7.49 ms | 16,384-entry dictionary captures longer phrases cleanly. |
| LZW (Unencrypted) | High (16-bit) | 10,506 B | 80.05 ms | 9.75 ms | Same size here since all phrases fit within 14-bit dictionary. |
| Deflate (Unencrypted) | Low (`zlib` 1) | 1,850 B | 0.58 ms | 0.98 ms | Fastest speed, slightly larger output than level 6/9. |
| Deflate (Unencrypted) | Medium (`zlib` 6) | 1,000 B | 2.32 ms | 0.56 ms | Best ratio reached at balanced setting. |
| Deflate (Unencrypted) | High (`zlib` 9) | 1,000 B | 1.74 ms | 0.62 ms | Matches level 6 on this repetitive text. |
| Deflate (AES-256-GCM) | Medium | 1,044 B | 55.86 ms | 52.71 ms | +44 B overhead (16B salt + 12B nonce + 16B GCM tag); ~53 ms PBKDF2 KDF cost. |

### Key Analytical Takeaways
1. **Why small files grow:** `.fcu` metadata adds ~45–54 bytes (plus Huffman's 9-byte-per-unique-symbol frequency table), so tiny files expand slightly.
2. **Why random/pre-compressed files expand:** High-entropy data (`firmware.bin`, `pixel.png`) has near-uniform byte distributions; lossless compression cannot shrink incompressible data (pigeonhole principle / Shannon entropy limit).
3. **Why Deflate wins on structured text/CSV:** Combining LZ77 long-range match pointers with Huffman entropy coding compresses `large_notes.txt` by **99.60%**, compared to **95.76%** (LZW) and **42.28%** (single-byte Huffman).

---

## 8. Testing and Results

All tests reside in [tests/test_compression_utility.py](file:///d:/Kushagra/College/OS-Project/tests/test_compression_utility.py) and were executed with `python -m unittest discover -s tests -v`. **Result: 18/18 tests PASSED in 4.834s**, confirming exact byte-for-byte restoration (`assertEqual(restored_bytes, original_bytes)`).

### Complete Test Case Table

| # | Test Method | Input / Scenario | Expected Result | Actual Result |
|---|---|---|---|---|
| 1 | `test_empty_and_single_symbol_roundtrips` | `b""`, `b"A"`, `b"Z"*500`, `bytes(range(256))` across all 3 algos & 3 levels | Exact byte-for-byte match | **Pass** |
| 2 | `test_huffman_levels_produce_identical_output` | `b"abracadabra "*100` at Low, Medium, High | Identical compressed bytes across levels | **Pass** |
| 3 | `test_lzw_large_random_triggers_dictionary_reset` | `70,000` random bytes (`os.urandom`) at 12/14/16 bits | Multiple `CLEAR_CODE` resets & exact restoration | **Pass** |
| 4 | `test_small_text_file` | `small.txt` (25 B) across all algos & levels | Valid `.fcu` metadata + exact byte restoration | **Pass** |
| 5 | `test_large_text_file` | `large_notes.txt` (~247.5 KB) across all 3 algos | Compressed size < original & exact byte match | **Pass** |
| 6 | `test_pdf_file` | `document.pdf` (`%PDF-1.4` + binary markers) | Valid header + exact PDF bytes restored | **Pass** |
| 7 | `test_image_png_and_jpg_bytes` | `pixel.png` (IHDR/IDAT/IEND) & `photo.jpg` (JFIF bytes) | Exact image bytes restored | **Pass** |
| 8 | `test_csv_file` | `metrics.csv` (3.5 KB tabular CSV) | Exact CSV bytes restored | **Pass** |
| 9 | `test_binary_file` | `firmware.bin` (8,192 random bytes) | Exact binary bytes restored | **Pass** |
| 10 | `test_empty_file` | `empty.txt` (0 B) | `.fcu` created & restored to 0 B | **Pass** |
| 11 | `test_unicode_content_and_filename` | `répört_नमस्ते.txt` with UTF-8 emojis/scripts + encryption | UTF-8 filename & content restored byte-for-byte | **Pass** |
| 12 | `test_never_overwrites_original_file` | Decompress into same directory containing `important.txt` | Original untouched; restored as `important (restored).txt` | **Pass** |
| 13 | `test_encryption_uses_unique_salt_and_nonce_and_rejects_wrong_password` | Encrypt twice with same password; decrypt with wrong/empty password | Distinct `salt` & `nonce`; `InvalidPasswordError` / `EncryptionError` | **Pass** |
| 14 | `test_corrupted_compressed_files` | Bad magic bytes, truncated file, bit-flipped payload | `CorruptedFileError` raised cleanly | **Pass** |
| 15 | `test_missing_file_raises_error` | Nonexistent input path for compress & decompress | `FileNotFoundCustomError` raised | **Pass** |
| 16 | `test_unsupported_algorithm_raises_error` | Unknown key `"bzip99"` & `.fcu` header with `algo_id=99` | `UnsupportedAlgorithmError` raised | **Pass** |
| 17 | `test_invalid_output_paths` | Nonexistent dir, file path as dir, empty output path | `InvalidPathError` raised | **Pass** |
| 18 | `test_compare_algorithms_returns_all_three` | `compare_algorithms` on `compare.txt` | Returns 3 `CompressionStats` (Huffman, LZW, Deflate) | **Pass** |

---

## 9. Advantages and Limitations

### Advantages of the Application
- **Educational Clarity & Transparency:** Implements Huffman and LZW cleanly from scratch with readable Python code, custom headers, and algorithm-level documentation right inside the GUI.
- **Strong Security Defaults:** Enforces compress-then-encrypt with AES-256-GCM, 200,000-iteration PBKDF2-HMAC-SHA256, unique random salt/nonce per file, and CRC32 corruption detection.
- **Zero Data Loss Protection:** Non-destructive file naming (`resolve_unique_output_path`) prevents overwriting original files or existing archives.
- **Responsive Desktop UX:** Multithreaded execution keeps the Tkinter UI interactive with real-time progress and side-by-side visual comparisons.

### Current Limitations (Based on Actual Implementation)
- **Single-File Operation Only:** Processes one file at a time; no multi-file batch queue or directory archiving.
- **In-Memory Processing:** `read_file_bytes` loads the entire input file into RAM (`Path.read_bytes()`), which limits suitability for very large (multi-gigabyte) files.
- **Pure-Python Bitwise Speed:** Bit-by-bit traversal in `algorithms/huffman.py` and `algorithms/lzw.py` is significantly slower (~50–200×) than C-compiled `zlib` (`deflate.py`) on large inputs.
- **Huffman Level Invariance:** Huffman Coding cannot adjust compression ratio across Low/Medium/High levels.
- **Custom Format Interoperability:** `.fcu` is a project-specific format and cannot be opened by third-party tools like WinRAR or 7-Zip.

### Technical Challenges Encountered & Solved
1. **LZW Bit-Width & Reset Synchronization:** Encoder and decoder must increment `bit_width` (9 → 10 → … → `max_bits`) and reset dictionaries on the exact same boundary; solved using late-change width transitions, explicit `CLEAR_CODE = 256`, and `KwKwK` handling.
2. **Single-Symbol Huffman Edge Case:** A file containing only one repeated byte creates a single-node tree with zero edges; solved by assigning 1-bit code `(0, 1)` and handling `num_unique == 1` explicitly in decompression.
3. **Tkinter Thread Safety:** Running heavy compression or 200,000-iteration PBKDF2 on the main thread freezes the GUI; solved using daemon `threading.Thread` workers dispatching UI updates via `root.after(0, ...)`.
4. **Safe Restoration Collisions:** Restoring an archive in the original file's folder could overwrite the original; solved with `resolve_unique_output_path(..., collision_tag="restored")`.

### Possible Immediate Improvements
- Streaming/chunked block compression for large files to bound RAM usage.
- Optional Cython/Numba or byte-lookup table acceleration for Huffman decoding (8-bit LUT instead of 1-bit tree walks).

---

## 10. Future Scope

> **Note:** All items below are **future enhancements not currently implemented** in the codebase.

1. **Batch File Compression:** Queue and compress/decompress multiple selected files in one operation.
2. **Folder / Directory Compression:** Recursively package directory trees (e.g., via `tar`-style index metadata inside `.fcu`) while preserving relative folder structures.
3. **Additional Compression Algorithms:** Integrate **LZMA** (`lzma` stdlib), **Bzip2** (`bz2` stdlib), **Brotli**, or **Zstandard (`zstd`)** for modern benchmark comparisons.
4. **Streaming / Chunked Processing:** Process files in fixed-size blocks (e.g., 1–4 MB chunks) so multi-gigabyte files can be compressed without exhausting RAM.
5. **Improved User Interface:** Drag-and-drop file loading, dark/light theme toggle, password strength meter, and exportable CSV/PDF benchmark reports.
6. **Cross-Platform Packaging:** Package standalone executables (`.exe`, `.app`, Linux AppImage) via PyInstaller and provide an optional CLI mode for scripting.

---

## 11. Conclusion

### Project Conclusion
The **File Compression Utility** successfully achieves all core objectives: it delivers a working, user-friendly Tkinter desktop application supporting Huffman Coding, LZW, and Deflate compression, optional AES-256-GCM password encryption, custom `.fcu` metadata preservation, quantitative statistics, and side-by-side algorithm benchmarking—verified by 18 passing automated tests with 100% byte-for-byte restoration fidelity.

### What We Learned
- How statistical entropy coding (Huffman), dynamic dictionary coding (LZW), and hybrid LZ77+Huffman (Deflate) behave differently across text, structured CSV, binary, and pre-compressed data.
- How bit-level serialization, big-endian binary headers (`struct`), and checksums (`CRC32`) ensure reliable cross-session file recovery.
- Why compression must precede encryption, and how modern AEAD ciphers (`AES-GCM`) combine secrecy with tamper detection.
- How to keep desktop GUIs responsive using background threads and thread-safe callbacks.

### Operating Systems & Computer Science Concepts Demonstrated
- **File Systems & Metadata Management:** Path validation, directory permissions, file extensions, binary headers, and collision-safe file creation.
- **Process/Thread Concurrency:** Separating CPU-bound compression/KDF tasks into worker threads from the GUI event loop.
- **Data Structures & Algorithms:** Priority queues/min-heaps (`heapq`), binary trees, hash tables (`dict`), bit-buffers, and time-space tradeoffs.
- **Information Theory & Security:** Shannon entropy limits on random data, PBKDF2 key stretching, salts/nonces, and authenticated encryption.

---

## 12. Viva Preparation (20 Questions & Answers)

1. **Q: Why is this project relevant to Operating Systems?**
   **A:** It interacts directly with OS file systems (path validation, permissions, non-destructive I/O, metadata preservation), uses multithreading to keep the UI event loop non-blocking, and illustrates storage/I/O optimization concepts used in OS file systems and archivers.
2. **Q: What is the difference between lossless and lossy compression?**
   **A:** Lossless compression (used in all three algorithms here) restores the exact original bytes bit-for-bit, whereas lossy compression (e.g., JPEG, MP3) discards perceptual details and cannot reconstruct exact original bytes.
3. **Q: How does Huffman Coding achieve compression?**
   **A:** It counts byte frequencies, builds a minimum-weight binary tree using a min-heap, and assigns shorter prefix-free bit codes to frequent bytes and longer codes to infrequent bytes.
4. **Q: Why do compression levels not affect Huffman Coding in this project?**
   **A:** Standard single-byte Huffman Coding already produces the optimal prefix-free code for a given frequency distribution; there is no adjustable dictionary or window-size parameter, so Low, Medium, and High behave identically.
5. **Q: What edge case occurs in Huffman Coding when a file has only one unique byte (e.g., `"AAAA"`)?**
   **A:** A 1-node tree has zero edges, so standard traversal produces an empty code. In `huffman.py`, we handle this by assigning a 1-bit code `(0, 1)` and reconstructing `bytes([symbol]) * orig_len` on decompression.
6. **Q: How does LZW work without storing its phrase dictionary in the compressed file?**
   **A:** Both encoder and decoder start with the same 256 single-byte entries (`0..255`) and add new phrases in lockstep as codes are emitted and read.
7. **Q: What is the LZW `KwKwK` edge case and how did you handle it?**
   **A:** It occurs when the encoder emits a newly added code before the decoder has added it (`code == next_code`). In `lzw.py`, the decoder resolves it as `prev_entry + prev_entry[0:1]`.
8. **Q: How do compression levels affect LZW in your implementation?**
   **A:** Low uses a 12-bit max dictionary (4,096 entries), Medium uses 14-bit (16,384 entries), and High uses 16-bit (65,536 entries). Larger dictionaries capture longer repeated patterns before emitting `CLEAR_CODE` (`256`) to reset.
9. **Q: What is Deflate and how does it outperform pure Huffman and LZW on text?**
   **A:** Deflate (`zlib`) combines LZ77 sliding-window match references with Huffman coding, eliminating both repeated substrings and symbol-frequency redundancy.
10. **Q: Why do tiny files or random binary files grow slightly after compression?**
    **A:** Two reasons: `.fcu` container metadata (45–54+ bytes, plus Huffman's frequency table) adds header overhead, and high-entropy random bytes cannot be compressed due to Shannon's entropy limit (pigeonhole principle).
11. **Q: What is stored in the custom `.fcu` file header?**
    **A:** Magic signature `FCU1`, version `1`, algorithm ID, level ID, encryption flag, original file size, UTF-8 original filename and extension, optional 16-byte salt & 12-byte nonce, payload size, and payload CRC32 checksum.
12. **Q: Why must you compress data *before* encrypting it?**
    **A:** Encrypted ciphertext appears statistically uniform (maximum entropy) and has no repeating patterns, so compressing after encryption fails to reduce file size.
13. **Q: Why did you choose AES-256-GCM over AES-CBC or AES-ECB?**
    **A:** AES-GCM is an Authenticated Encryption with Associated Data (AEAD) cipher—it provides confidentiality and generates an authentication tag that automatically detects wrong passwords or ciphertext tampering (`InvalidTag`).
14. **Q: What are the roles of the salt and nonce in `encryption.py`?**
    **A:** The 16-byte random `salt` prevents rainbow-table/precomputed attacks on PBKDF2 key derivation (`200,000` iterations), while the 12-byte random `nonce` ensures AES-GCM never reuses a keystream across encryptions with the same key.
15. **Q: How does your app verify whether a user entered the wrong password?**
    **A:** `AESGCM.decrypt` verifies the GCM authentication tag; an incorrect password derives the wrong key, causing `InvalidTag`, which is caught and raised as `InvalidPasswordError`.
16. **Q: How are corrupted `.fcu` files detected?**
    **A:** `unpack_file` verifies the `FCU1` magic header, format version, supported algorithm ID, exact payload byte length, and `zlib.crc32` payload checksum before decryption/decompression.
17. **Q: How is Compression Ratio calculated in `core/statistics.py`?**
    **A:** `compression_ratio = original_size / compressed_size`, and `space_saved_percent = ((original_size - compressed_size) / original_size) * 100`.
18. **Q: Which Python data structures were key to this project?**
    **A:** `heapq` (min-heap) and binary tree nodes for Huffman, hash maps (`dict`) for LZW phrase lookup, `bytearray` for mutable bit-packing, and `dataclasses` for structured headers/statistics.
19. **Q: Why does `gui/app.py` use `threading.Thread` and `root.after`?**
    **A:** Long-running compression or 200,000-iteration PBKDF2 would freeze Tkinter's main event loop. Running work in a daemon thread and scheduling UI updates via `root.after(0, ...)` keeps the GUI responsive and thread-safe.
20. **Q: How do you ensure original files are never overwritten during decompression?**
    **A:** `resolve_unique_output_path` in `utils/file_handler.py` checks if the target path already exists and appends ` (restored)` or incrementing numbers (`(restored 2)`) before writing.

---

## 13. PowerPoint Slide Structure (15 Slides)

### Slide 1: Title Slide
- **Title:** File Compression and Decompression Utility
- **Bullet Points:**
  - Operating Systems Course Project
  - Lossless Compression (Huffman, LZW, Deflate) + AES-256-GCM Encryption
  - Built with Python 3 & Tkinter
  - Presenter: [Student Name / Roll Number]
- **Visual Suggestion:** Clean title banner with an app screenshot or icon graphic representing file compression + padlock.
- **Speaker Notes:** "Good morning/afternoon everyone. Today I am presenting our Operating Systems project: the File Compression and Decompression Utility, a Python desktop application that implements Huffman Coding, LZW, and Deflate alongside authenticated password encryption."

### Slide 2: Introduction
- **Title:** Introduction
- **Bullet Points:**
  - Desktop utility for compressing, decompressing, securing, and benchmarking files.
  - Supports all file types: text, documents, images, CSV, and raw binary files.
  - Combines custom from-scratch algorithms (Huffman, LZW) with Python's `zlib` (Deflate).
  - Features a beginner-friendly Tkinter GUI with live statistics and algorithm comparison.
- **Visual Suggestion:** Main application GUI screenshot (`Compress & Decompress` tab).
- **Speaker Notes:** "File compression is essential in operating systems and everyday computing to save disk space and bandwidth. Our application gives users a clean interface to compress any file, protect it with a password, and directly compare how different algorithms perform."

### Slide 3: Problem Statement
- **Title:** Problem Statement
- **Bullet Points:**
  - Standard OS compression tools act as black boxes with no visibility into algorithm performance.
  - Users cannot easily compare how different algorithms behave on text vs. binary vs. pre-compressed files.
  - Many student prototypes ignore binary files, filename/extension restoration, corruption checks, or strong encryption.
  - Need for a safe, non-destructive utility demonstrating real OS & algorithmic trade-offs.
- **Visual Suggestion:** Split comparison diagram: "Black-Box Archiver" vs. "Transparent Educational Utility".
- **Speaker Notes:** "Most built-in tools hide how compression works and don't let you compare algorithms side-by-side. We wanted to build a complete, safe utility that handles arbitrary binary files, preserves metadata, detects corruption, and shows real compression metrics."

### Slide 4: Objectives
- **Title:** Project Objectives
- **Bullet Points:**
  - Implement Huffman Coding and LZW from scratch, plus Deflate via `zlib`.
  - Design a custom `.fcu` format preserving filename, extension, algorithm, level, and CRC32 checksum.
  - Support three compression levels (`low`, `medium`, `high`) accurately.
  - Add optional AES-256-GCM password encryption (compress first, encrypt afterward).
  - Display detailed statistics and side-by-side algorithm comparisons without overwriting original files.
- **Visual Suggestion:** Numbered 5-pillar objective diagram.
- **Speaker Notes:** "Our main objectives were to implement two classic algorithms from scratch, pair them with industry-standard Deflate, create a safe self-describing file format, secure payloads with modern AES-GCM encryption, and verify everything with automated tests."

### Slide 5: Technologies Used
- **Title:** Technologies Used
- **Bullet Points:**
  - **Python 3.13:** Core application logic, data structures, and file I/O.
  - **Tkinter & ttk:** Cross-platform desktop GUI, tabs, tables (`Treeview`), and charts (`Canvas`).
  - **`zlib` (Stdlib):** Deflate compression (`level 1/6/9`) and `CRC32` checksums.
  - **`cryptography` (`AESGCM`, `PBKDF2HMAC`):** Key derivation and AES-256-GCM authenticated encryption.
  - **`heapq`, `struct`, `threading`, `unittest`:** Trees, binary packing, non-blocking UI, and 18 automated tests.
- **Visual Suggestion:** 2×3 technology stack grid table.
- **Speaker Notes:** "We kept external dependencies minimal—only the `cryptography` library is required outside Python's standard library, making the project lightweight, portable, and easy to set up."

### Slide 6: System Architecture
- **Title:** System Architecture
- **Bullet Points:**
  - **Layered Design:** Presentation (`gui/app.py`) → Orchestration (`core/compressor.py`, `decompressor.py`) → Core Services (`file_format.py`, `encryption.py`, `statistics.py`) → Algorithms (`algorithms/`) & Utilities (`utils/file_handler.py`).
  - Background `threading.Thread` workers keep the GUI responsive during heavy tasks.
  - Uniform `compress(data, level)` / `decompress(payload)` interface allows easy algorithm swapping.
- **Visual Suggestion:** Rendered Mermaid flowchart from Section 3 showing data flow from GUI to core modules and `.fcu` output.
- **Speaker Notes:** "The codebase is organized into clean, single-responsibility modules. The GUI delegates heavy work to background threads in `core/compressor.py` and `core/decompressor.py`, which coordinate the algorithms, encryption, custom `.fcu` formatting, and safe file handling."

### Slide 7: Compression Algorithms
- **Title:** Compression Algorithms & Comparison
- **Bullet Points:**
  - **Huffman Coding (`huffman.py`):** Optimal variable-length prefix codes via min-heap (`heapq`); level-invariant.
  - **LZW (`lzw.py`):** Dynamic dictionary (`257..2^max_bits`), variable 9–16 bit codes, `CLEAR_CODE=256`, levels control max dictionary size (12/14/16-bit).
  - **Deflate (`deflate.py`):** `zlib` LZ77 + Huffman hybrid; levels 1, 6, and 9 tune speed vs. ratio.
- **Visual Suggestion:** Algorithm comparison table from Section 4 (Technique, Advantages, Limitations, Level Behavior).
- **Speaker Notes:** "We implemented Huffman and LZW from scratch and wrapped `zlib` for Deflate. Notice how we honestly document compression levels: LZW scales dictionary bit-width from 12 to 16 bits, Deflate scales `zlib` levels 1 to 9, while Huffman is optimal for single-byte frequencies and stays constant across levels."

### Slide 8: Encryption and Security
- **Title:** Encryption and Security Workflow
- **Bullet Points:**
  - **Rule:** Compress *first*, encrypt *afterward* (encrypted data has high entropy and won't compress).
  - **Key Derivation:** PBKDF2-HMAC-SHA256 (`200,000` iterations) with unique random 16-byte `salt`.
  - **Cipher:** AES-256-GCM with unique random 12-byte `nonce` and 16-byte authentication tag.
  - **Verification & Integrity:** CRC32 detects `.fcu` corruption; GCM `InvalidTag` catches wrong passwords.
- **Visual Suggestion:** Pipeline diagram: `Raw File → Compress → PBKDF2 + AES-256-GCM → .fcu Header + CRC32`.
- **Speaker Notes:** "Security is built around compress-then-encrypt. Every encrypted file gets a fresh random salt and nonce. During decryption, CRC32 catches file corruption first, and AES-GCM's authentication tag automatically rejects incorrect passwords."

### Slide 9: Application Features
- **Title:** Key Application Features
- **Bullet Points:**
  - **File & Output Pickers:** Supports any file type; auto-inspects `.fcu` archive metadata on selection.
  - **Algorithm & Level Controls:** Dropdown + radio buttons with real-time explanatory hints.
  - **Encryption Controls:** Optional password field with show/hide toggle.
  - **Statistics Dashboard:** Reports original size, compressed size, bytes saved, ratio, %, and time.
  - **Comparison Tab:** Benchmarks all 3 algorithms with a `Treeview` table and `Canvas` bar chart.
- **Visual Suggestion:** Annotated screenshots of the **Compress & Decompress** tab and **Algorithm Comparison** tab.
- **Speaker Notes:** "Every UI control maps directly to working backend logic. Selecting a `.fcu` file even previews its stored metadata—original filename, algorithm, and encryption status—before you click Decompress."

### Slide 10: Implementation and Workflow
- **Title:** Custom `.fcu` Format & Execution Workflow
- **Bullet Points:**
  - **`.fcu` Header:** `FCU1` magic (4B), version, algo ID, level ID, flags, original size (8B), UTF-8 filename & extension, optional salt/nonce, payload size, and CRC32.
  - **Non-Destructive Paths:** `resolve_unique_output_path` adds ` (1)` or ` (restored)` on collisions so source files are never overwritten.
  - **Byte Verification:** Decompressor validates `len(restored_data) == header.original_size`.
- **Visual Suggestion:** Binary layout block diagram of the `.fcu` header structure.
- **Speaker Notes:** "Our custom `.fcu` binary container ensures we never lose the original filename or extension—even for Unicode filenames—and protects users by never overwriting existing files in the output folder."

### Slide 11: Testing and Performance Results
- **Title:** Testing & Measured Benchmark Results
- **Bullet Points:**
  - **Automated Suite:** 18/18 tests passing (`unittest`) across TXT, PDF, PNG/JPG, CSV, binary, empty, and Unicode files.
  - **Error Cases Verified:** Wrong passwords, corrupted/truncated archives, missing files, unknown algorithms, invalid output paths.
  - **Observed Benchmarks (`large_notes.txt`, 247.5 KB):**
    - Deflate: **99.60% saved** (1,000 B, 1.75 ms)
    - LZW: **95.76% saved** (10,506 B, 85.90 ms)
    - Huffman: **42.28% saved** (142,849 B, 84.28 ms)
- **Visual Suggestion:** Benchmark summary table (from Section 7 Table 1) + 18/18 test pass badge.
- **Speaker Notes:** "All 18 automated tests passed, confirming byte-for-byte restoration. Our benchmarks clearly show Deflate achieving 99.6% savings on repetitive text, while high-entropy random binaries slightly expand—proving Shannon's entropy limit in practice."

### Slide 12: Advantages and Limitations
- **Title:** Advantages and Current Limitations
- **Bullet Points:**
  - **Advantages:** Modular code, from-scratch Huffman & LZW, strong AES-256-GCM security, zero file-overwrite risk, visual comparison.
  - **Limitations:** Single-file processing only; loads entire file into RAM (`read_bytes()`); pure-Python Huffman/LZW is slower than C `zlib`; `.fcu` is custom/non-standard.
  - **Challenges Solved:** LZW bit-width & `CLEAR_CODE` sync, single-symbol Huffman edge case, and thread-safe Tkinter updates.
- **Visual Suggestion:** Two-column "Strengths vs. Current Limitations" comparison card.
- **Speaker Notes:** "Being honest about engineering trade-offs is important: our Python implementations are clean and educational, while `zlib` runs in C. Also, our current design processes one file in memory rather than streaming multi-gigabyte directories."

### Slide 13: Future Scope
- **Title:** Future Enhancements
- **Bullet Points:**
  - **Batch & Folder Compression:** Multi-file selection and recursive directory archiving.
  - **Streaming Chunked I/O:** Process huge multi-GB files in fixed-size blocks to reduce RAM usage.
  - **More Algorithms:** Add LZMA, Bzip2, Brotli, or Zstandard (`zstd`) to the comparison suite.
  - **UX & Distribution:** Drag-and-drop support, dark theme, exportable CSV/PDF reports, and standalone executables.
- **Visual Suggestion:** Roadmap timeline (`Current v1.0` → `Streaming & Batch` → `More Algorithms & Packaging`).
- **Speaker Notes:** "For future versions, the modular architecture makes it straightforward to add batch/folder support, chunked streaming for very large files, and modern algorithms like Zstandard."

### Slide 14: Conclusion
- **Title:** Conclusion
- **Bullet Points:**
  - Delivered a complete, tested, and user-friendly desktop File Compression Utility.
  - Demonstrated OS concepts: file systems, metadata headers, multithreaded UI, and cryptographic security.
  - Showed real-world algorithmic trade-offs between Huffman, LZW, and Deflate across diverse file formats.
- **Visual Suggestion:** Summary takeaway boxes: `3 Algorithms` | `AES-256-GCM Security` | `18/18 Tests Passed`.
- **Speaker Notes:** "In conclusion, this project brought together Operating Systems file handling, core compression algorithms, and modern authenticated encryption into one practical desktop utility verified by full end-to-end tests."

### Slide 15: Thank You
- **Title:** Thank You & Q&A
- **Bullet Points:**
  - Thank you for your attention!
  - Live Demo & Questions Welcome.
  - Project Repository: `OS-Project/` (`python main.py`)
- **Visual Suggestion:** Clean closing slide with contact/team details and "Questions?" prompt.
- **Speaker Notes:** "Thank you for your time. I would now be happy to demonstrate the application live or answer any questions."
