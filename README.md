# File Compression Utility

A desktop file compression, decompression, encryption, and algorithm benchmarking application built with **Python** and **Tkinter** for an Operating Systems course project.

## Features

- **Three Compression Algorithms**:
  1. **Huffman Coding** (implemented from scratch using a binary tree and min-heap)
  2. **LZW — Lempel-Ziv-Welch** (implemented from scratch with variable-width bit packing and dictionary reset)
  3. **Deflate** (using Python's built-in `zlib` library)
- **Universal File Support**: Compresses and restores any file format (`.txt`, `.pdf`, `.docx`, `.png`, `.jpg`, `.csv`, `.zip`, arbitrary binary files, empty files, and Unicode filenames/contents).
- **Custom `.fcu` Archive Format**: Preserves the algorithm ID, compression level, encryption metadata, original filename, original extension, original size, and a CRC32 payload checksum.
- **Three Compression Levels (Low / Medium / High)** — documented accurately per algorithm (see below).
- **Optional Password-Based Encryption**:
  - Compresses data first, then encrypts with **AES-256-GCM** using a key derived via **PBKDF2-HMAC-SHA256** (200,000 iterations).
  - Generates a unique random 16-byte salt and 12-byte nonce per encrypted file.
  - Verifies passwords on decryption and reports clear errors for wrong passwords or corrupted data.
- **Statistics & Side-by-Side Comparison**:
  - Displays original size, compressed size, space saved (bytes & %), compression ratio, and compression/decompression time.
  - Compares Huffman, LZW, and Deflate on the same file with a table and visual bar chart.
- **Non-Destructive File Handling**: Never overwrites original files; automatically generates unique filenames when collisions occur.

---

## How Compression Levels Affect Each Algorithm

| Algorithm | Low | Medium | High |
|---|---|---|---|
| **Huffman Coding** | Standard optimal prefix codes | Standard optimal prefix codes | Standard optimal prefix codes |
| **LZW** | 12-bit max dictionary (4,096 entries) | 14-bit max dictionary (16,384 entries) | 16-bit max dictionary (65,536 entries) |
| **Deflate (`zlib`)** | `zlib` level `1` (fastest) | `zlib` level `6` (balanced) | `zlib` level `9` (best compression) |

> **Note on Huffman Coding:** Standard single-symbol Huffman Coding always produces the optimal prefix-free code for the file's exact byte frequencies, so it does not have a speed-vs-ratio knob. Low, Medium, and High produce identical output for Huffman.

---

## Project Structure

```text
OS-Project/
├── main.py
├── requirements.txt
├── README.md
├── algorithms/
│   ├── __init__.py
│   ├── huffman.py
│   ├── lzw.py
│   └── deflate.py
├── core/
│   ├── __init__.py
│   ├── compressor.py
│   ├── decompressor.py
│   ├── encryption.py
│   ├── file_format.py
│   └── statistics.py
├── gui/
│   ├── __init__.py
│   └── app.py
├── utils/
│   ├── __init__.py
│   └── file_handler.py
└── tests/
    ├── __init__.py
    └── test_compression_utility.py
```

---

## Installation & Setup

### Prerequisites
- Python **3.10+** (tested on Python 3.13) with **Tkinter** (included with standard Python on Windows/macOS; on Debian/Ubuntu install `python3-tk`).

### Install Dependencies
```bash
pip install -r requirements.txt
```

---

## Running the Application

```bash
python main.py
```

### Quick Walkthrough
1. Click **Select File...** to choose any file (or a `.fcu` file to decompress).
2. Choose an **Output Folder** (defaults to the selected file's directory).
3. Select the **Algorithm** (`Huffman Coding`, `LZW`, or `Deflate (zlib)`) and **Compression Level**.
4. Optionally check **Enable Password Encryption** and enter a password.
5. Click **Compress File** (creates `<filename>.fcu`) or **Decompress File (.fcu)** (restores original file).
6. Use the **Algorithm Comparison** tab to benchmark all three algorithms on the selected file.

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```
