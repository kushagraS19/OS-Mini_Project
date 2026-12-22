"""Comprehensive unit and integration tests for File Compression Utility."""

from __future__ import annotations

import os
from pathlib import Path
import struct
import tempfile
import unittest
import zlib

from algorithms import deflate, huffman, lzw
from core.compressor import compare_algorithms, compress_file
from core.decompressor import decompress_file, inspect_compressed_file
from core.encryption import EncryptionError, InvalidPasswordError
from core.file_format import (
    MAGIC,
    CorruptedFileError,
    UnsupportedAlgorithmError,
    pack_file,
)
from utils.file_handler import FileNotFoundCustomError, InvalidPathError


def _make_sample_pdf_bytes() -> bytes:
    """Create a syntactically realistic PDF byte sequence with binary markers."""
    return (
        b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\n"
        b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
    )


def _make_sample_png_bytes() -> bytes:
    """Create a valid 1x1 RGB PNG byte sequence."""
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


class TestAlgorithmsDirectly(unittest.TestCase):
    """Direct unit tests for Huffman, LZW, and Deflate algorithms."""

    def test_empty_and_single_symbol_roundtrips(self) -> None:
        samples = [b"", b"A", b"Z" * 500, bytes(range(256))]
        for mod in (huffman, lzw, deflate):
            for level in ("low", "medium", "high"):
                for data in samples:
                    compressed = mod.compress(data, level=level)
                    restored = mod.decompress(compressed)
                    self.assertEqual(restored, data, f"Failed for {mod.__name__} {level}")

    def test_huffman_levels_produce_identical_output(self) -> None:
        data = b"abracadabra " * 100
        low_out = huffman.compress(data, "low")
        med_out = huffman.compress(data, "medium")
        high_out = huffman.compress(data, "high")
        self.assertEqual(low_out, med_out)
        self.assertEqual(med_out, high_out)

    def test_lzw_large_random_triggers_dictionary_reset(self) -> None:
        # 70 KB random bytes forces 12-bit, 14-bit, and 16-bit dictionary resets.
        data = os.urandom(70_000)
        for level in ("low", "medium", "high"):
            compressed = lzw.compress(data, level=level)
            restored = lzw.decompress(compressed)
            self.assertEqual(restored, data)


class TestFileFormatsAndWorkflows(unittest.TestCase):
    """Integration tests covering file types, metadata, encryption, and errors."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.src_dir = self.root / "src"
        self.out_dir = self.root / "out"
        self.restore_dir = self.root / "restored"
        self.src_dir.mkdir()
        self.out_dir.mkdir()
        self.restore_dir.mkdir()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _run_roundtrip_for_file(
        self,
        filename: str,
        content: bytes,
        encrypt: bool = False,
        password: str = "",
    ) -> None:
        src_path = self.src_dir / filename
        src_path.write_bytes(content)

        for algo in ("huffman", "lzw", "deflate"):
            for level in ("low", "medium", "high"):
                cstats = compress_file(
                    input_path=src_path,
                    output_dir=self.out_dir,
                    algorithm_key=algo,
                    level=level,
                    encrypt=encrypt,
                    password=password,
                )
                archive_path = Path(cstats.output_path)
                self.assertTrue(archive_path.exists())
                self.assertEqual(cstats.original_size, len(content))
                self.assertGreaterEqual(cstats.compression_time_sec, 0.0)

                header = inspect_compressed_file(archive_path)
                self.assertEqual(header.original_filename, filename)
                self.assertEqual(header.original_extension, Path(filename).suffix)
                self.assertEqual(header.algorithm_key, algo)
                self.assertEqual(header.level, level)
                self.assertEqual(header.is_encrypted, encrypt)

                dstats = decompress_file(
                    input_path=archive_path,
                    output_dir=self.restore_dir,
                    password=password,
                )
                restored_path = Path(dstats.output_path)
                self.assertTrue(restored_path.exists())
                self.assertEqual(restored_path.read_bytes(), content)
                self.assertGreaterEqual(dstats.decompression_time_sec, 0.0)

    def test_small_text_file(self) -> None:
        self._run_roundtrip_for_file("small.txt", b"Hello, Operating Systems!")

    def test_large_text_file(self) -> None:
        large_text = (
            "The quick brown fox jumps over the lazy dog. "
            "Process scheduling, virtual memory, and file systems.\n"
        ).encode("utf-8") * 2500  # ~245 KB
        src_path = self.src_dir / "large_notes.txt"
        src_path.write_bytes(large_text)

        for algo in ("huffman", "lzw", "deflate"):
            cstats = compress_file(src_path, self.out_dir, algo, level="medium")
            self.assertLess(cstats.compressed_size, len(large_text))
            dstats = decompress_file(cstats.output_path, self.restore_dir)
            self.assertEqual(Path(dstats.output_path).read_bytes(), large_text)

    def test_pdf_file(self) -> None:
        self._run_roundtrip_for_file("document.pdf", _make_sample_pdf_bytes())

    def test_image_png_and_jpg_bytes(self) -> None:
        self._run_roundtrip_for_file("pixel.png", _make_sample_png_bytes())
        fake_jpg = b"\xff\xd8\xff\xe0\x00\x10JFIF" + os.urandom(1024) + b"\xff\xd9"
        self._run_roundtrip_for_file("photo.jpg", fake_jpg)

    def test_csv_file(self) -> None:
        csv_bytes = (
            "id,name,algorithm,ratio\n"
            "1,report.txt,deflate,3.45\n"
            "2,data.csv,lzw,2.80\n"
        ).encode("utf-8") * 50
        self._run_roundtrip_for_file("metrics.csv", csv_bytes)

    def test_binary_file(self) -> None:
        self._run_roundtrip_for_file("firmware.bin", os.urandom(8192))

    def test_empty_file(self) -> None:
        self._run_roundtrip_for_file("empty.txt", b"")

    def test_unicode_content_and_filename(self) -> None:
        unicode_text = (
            "Unicode Test: नमस्ते दुनिया • 日本語テスト • Café • 🚀🔐📁\n" * 40
        ).encode("utf-8")
        self._run_roundtrip_for_file("répört_नमस्ते.txt", unicode_text, encrypt=True, password="p@ssword-🔑")

    def test_never_overwrites_original_file(self) -> None:
        original_content = b"Do not overwrite me!" * 20
        src_path = self.src_dir / "important.txt"
        src_path.write_bytes(original_content)

        cstats = compress_file(src_path, self.src_dir, "deflate", level="medium")
        dstats = decompress_file(cstats.output_path, self.src_dir)

        restored_path = Path(dstats.output_path)
        self.assertNotEqual(restored_path, src_path)
        self.assertEqual(src_path.read_bytes(), original_content)
        self.assertEqual(restored_path.read_bytes(), original_content)

    def test_encryption_uses_unique_salt_and_nonce_and_rejects_wrong_password(self) -> None:
        src_path = self.src_dir / "secret.txt"
        src_path.write_bytes(b"Confidential OS project data" * 30)

        s1 = compress_file(src_path, self.out_dir, "deflate", "medium", True, "correct-pw")
        s2 = compress_file(src_path, self.out_dir, "deflate", "medium", True, "correct-pw")

        h1 = inspect_compressed_file(s1.output_path)
        h2 = inspect_compressed_file(s2.output_path)
        self.assertNotEqual(h1.salt, h2.salt)
        self.assertNotEqual(h1.nonce, h2.nonce)

        with self.assertRaises(InvalidPasswordError):
            decompress_file(s1.output_path, self.restore_dir, password="wrong-password")

        with self.assertRaises(InvalidPasswordError):
            decompress_file(s1.output_path, self.restore_dir, password="")

        with self.assertRaises(EncryptionError):
            compress_file(src_path, self.out_dir, "deflate", "medium", True, "")

    def test_corrupted_compressed_files(self) -> None:
        src_path = self.src_dir / "data.txt"
        src_path.write_bytes(b"Sample text for corruption tests" * 20)
        cstats = compress_file(src_path, self.out_dir, "huffman", "medium")
        archive_bytes = Path(cstats.output_path).read_bytes()

        # 1. Invalid magic header
        bad_magic = self.out_dir / "bad_magic.fcu"
        bad_magic.write_bytes(b"BAD!" + archive_bytes[4:])
        with self.assertRaises(CorruptedFileError):
            decompress_file(bad_magic, self.restore_dir)

        # 2. Truncated archive
        truncated = self.out_dir / "truncated.fcu"
        truncated.write_bytes(archive_bytes[:-5])
        with self.assertRaises(CorruptedFileError):
            decompress_file(truncated, self.restore_dir)

        # 3. Flipped payload bit (CRC32 mismatch)
        flipped = bytearray(archive_bytes)
        flipped[-1] ^= 0xFF
        corrupted_payload = self.out_dir / "flipped.fcu"
        corrupted_payload.write_bytes(bytes(flipped))
        with self.assertRaises(CorruptedFileError):
            decompress_file(corrupted_payload, self.restore_dir)

    def test_missing_file_raises_error(self) -> None:
        missing = self.src_dir / "does_not_exist.txt"
        with self.assertRaises(FileNotFoundCustomError):
            compress_file(missing, self.out_dir, "deflate")
        with self.assertRaises(FileNotFoundCustomError):
            decompress_file(missing, self.restore_dir)

    def test_unsupported_algorithm_raises_error(self) -> None:
        src_path = self.src_dir / "sample.txt"
        src_path.write_bytes(b"abc")

        with self.assertRaises(UnsupportedAlgorithmError):
            compress_file(src_path, self.out_dir, "bzip99")

        # Craft a valid .fcu header, then overwrite algorithm ID byte (offset 5) with 99
        packed = bytearray(
            pack_file(
                algorithm_key="deflate",
                level="medium",
                is_encrypted=False,
                original_size=3,
                original_filename="sample.txt",
                original_extension=".txt",
                payload=deflate.compress(b"abc"),
            )
        )
        self.assertEqual(packed[:4], MAGIC)
        packed[5] = 99
        bad_algo_file = self.out_dir / "unknown_algo.fcu"
        bad_algo_file.write_bytes(bytes(packed))

        with self.assertRaises(UnsupportedAlgorithmError):
            decompress_file(bad_algo_file, self.restore_dir)

    def test_invalid_output_paths(self) -> None:
        src_path = self.src_dir / "sample.txt"
        src_path.write_bytes(b"hello")

        nonexistent_dir = self.root / "no_such_dir"
        with self.assertRaises(InvalidPathError):
            compress_file(src_path, nonexistent_dir, "deflate")

        file_as_dir = self.src_dir / "sample.txt"
        with self.assertRaises(InvalidPathError):
            compress_file(src_path, file_as_dir, "deflate")

        with self.assertRaises(InvalidPathError):
            compress_file(src_path, "", "deflate")

    def test_compare_algorithms_returns_all_three(self) -> None:
        src_path = self.src_dir / "compare.txt"
        src_path.write_bytes(b"Operating system file compression comparison! " * 100)
        results = compare_algorithms(src_path, level="medium")
        self.assertEqual([r.algorithm_key for r in results], ["huffman", "lzw", "deflate"])
        for res in results:
            self.assertEqual(res.original_size, src_path.stat().st_size)
            self.assertGreater(res.compressed_size, 0)


if __name__ == "__main__":
    unittest.main()
