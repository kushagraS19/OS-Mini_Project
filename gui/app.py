"""Tkinter desktop GUI for File Compression Utility."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable, List, Optional

from algorithms import ALGORITHMS
from core.compressor import compare_algorithms, compress_file
from core.decompressor import decompress_file, inspect_compressed_file
from core.encryption import EncryptionError, InvalidPasswordError
from core.file_format import (
    COMPRESSED_EXTENSION,
    CorruptedFileError,
    FileFormatError,
    FileHeader,
    UnsupportedAlgorithmError,
)
from core.statistics import (
    CompressionStats,
    DecompressionStats,
    format_bytes,
    format_duration,
)
from utils.file_handler import (
    FileHandlerError,
    FileNotFoundCustomError,
    InvalidPathError,
)

# Color palette for a clean, modern desktop look
BG_APP = "#F4F6F9"
BG_HEADER = "#1E293B"
FG_HEADER = "#F8FAFC"
FG_SUBHEADER = "#CBD5E1"
BG_CARD = "#FFFFFF"
ACCENT_BLUE = "#2563EB"
ACCENT_TEAL = "#0D9488"
ACCENT_AMBER = "#D97706"
TEXT_PRIMARY = "#0F172A"
TEXT_MUTED = "#475569"
BORDER_COLOR = "#CBD5E1"


class FileCompressionApp:
    """Main Tkinter application controller for File Compression Utility."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("File Compression Utility")
        self.root.geometry("980x760")
        self.root.minsize(900, 680)
        self.root.configure(bg=BG_APP)

        # State variables
        self.selected_file_var = tk.StringVar(value="")
        self.file_info_var = tk.StringVar(value="No file selected")
        self.archive_info_var = tk.StringVar(value="")
        self.output_dir_var = tk.StringVar(value="")
        self.output_dir_customized = False

        self.algo_display_to_key = {
            info["name"]: key for key, info in ALGORITHMS.items()
        }
        self.algo_key_to_display = {
            key: info["name"] for key, info in ALGORITHMS.items()
        }
        self.algorithm_var = tk.StringVar(value=ALGORITHMS["deflate"]["name"])
        self.level_var = tk.StringVar(value="medium")
        self.level_hint_var = tk.StringVar(value="")

        self.encrypt_var = tk.BooleanVar(value=False)
        self.password_var = tk.StringVar(value="")
        self.show_password_var = tk.BooleanVar(value=False)

        self.progress_var = tk.DoubleVar(value=0.0)
        self.status_var = tk.StringVar(
            value="Ready. Select a file to compress, decompress, or compare algorithms."
        )

        self.is_busy = False
        self.last_output_dir: Optional[str] = None
        self.comparison_results: List[CompressionStats] = []

        # Stat display variables
        self.stat_vars = {
            "operation": tk.StringVar(value="—"),
            "algorithm": tk.StringVar(value="—"),
            "encryption": tk.StringVar(value="—"),
            "original_size": tk.StringVar(value="—"),
            "compressed_size": tk.StringVar(value="—"),
            "space_saved": tk.StringVar(value="—"),
            "ratio": tk.StringVar(value="—"),
            "saved_pct": tk.StringVar(value="—"),
            "elapsed_time": tk.StringVar(value="—"),
            "output_path": tk.StringVar(value="—"),
        }

        self._configure_styles()
        self._build_ui()
        self._update_level_hint()
        self._update_password_state()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        available_themes = style.theme_names()
        if "clam" in available_themes:
            style.theme_use("clam")

        base_font = ("Segoe UI", 10)
        bold_font = ("Segoe UI", 10, "bold")
        section_font = ("Segoe UI", 10, "bold")

        style.configure(".", font=base_font, background=BG_APP, foreground=TEXT_PRIMARY)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure(
            "Card.TLabelframe",
            background=BG_CARD,
            bordercolor=BORDER_COLOR,
            relief="solid",
            borderwidth=1,
        )
        style.configure(
            "Card.TLabelframe.Label",
            background=BG_CARD,
            foreground=TEXT_PRIMARY,
            font=section_font,
        )
        style.configure("Card.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY)
        style.configure("Muted.TLabel", background=BG_CARD, foreground=TEXT_MUTED, font=("Segoe UI", 9))
        style.configure("Info.TLabel", background=BG_CARD, foreground=ACCENT_BLUE, font=("Segoe UI", 9, "bold"))
        style.configure("Card.TRadiobutton", background=BG_CARD, foreground=TEXT_PRIMARY)
        style.configure("Card.TCheckbutton", background=BG_CARD, foreground=TEXT_PRIMARY)

        style.configure("TNotebook", background=BG_APP, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(14, 7), font=bold_font)

        style.configure(
            "Primary.TButton",
            font=bold_font,
            padding=(14, 8),
        )
        style.configure(
            "Secondary.TButton",
            font=base_font,
            padding=(12, 7),
        )
        style.configure("Treeview", rowheight=26, font=base_font)
        style.configure("Treeview.Heading", font=bold_font)

    def _build_ui(self) -> None:
        # Top Header Banner
        header = tk.Frame(self.root, bg=BG_HEADER, padx=20, pady=14)
        header.pack(fill="x")

        tk.Label(
            header,
            text="File Compression Utility",
            bg=BG_HEADER,
            fg=FG_HEADER,
            font=("Segoe UI", 17, "bold"),
        ).pack(anchor="w")

        tk.Label(
            header,
            text="Operating Systems Project  •  Huffman Coding, LZW & Deflate (zlib)  •  AES-256-GCM Encryption",
            bg=BG_HEADER,
            fg=FG_SUBHEADER,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(2, 0))

        # Main Navigation Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=16, pady=(12, 8))

        self.tab_main = ttk.Frame(self.notebook, padding=10)
        self.tab_compare = ttk.Frame(self.notebook, padding=10)
        self.tab_about = ttk.Frame(self.notebook, padding=10)

        self.notebook.add(self.tab_main, text="  Compress & Decompress  ")
        self.notebook.add(self.tab_compare, text="  Algorithm Comparison  ")
        self.notebook.add(self.tab_about, text="  How It Works  ")

        self._build_main_tab()
        self._build_compare_tab()
        self._build_about_tab()

        # Bottom Progress & Status Bar
        status_frame = tk.Frame(self.root, bg=BG_APP, padx=16, pady=8)
        status_frame.pack(fill="x", side="bottom")

        self.progress_bar = ttk.Progressbar(
            status_frame,
            variable=self.progress_var,
            maximum=100,
            mode="determinate",
        )
        self.progress_bar.pack(fill="x", pady=(0, 6))

        status_row = tk.Frame(status_frame, bg=BG_APP)
        status_row.pack(fill="x")

        tk.Label(
            status_row,
            text="Status:",
            bg=BG_APP,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        tk.Label(
            status_row,
            textvariable=self.status_var,
            bg=BG_APP,
            fg=TEXT_PRIMARY,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(side="left", fill="x", expand=True, padx=(6, 0))

    def _build_main_tab(self) -> None:
        # 1. File & Output Selection Card
        file_card = ttk.LabelFrame(
            self.tab_main,
            text=" 1. File & Output Directory ",
            style="Card.TLabelframe",
            padding=12,
        )
        file_card.pack(fill="x", pady=(0, 10))
        file_card.columnconfigure(1, weight=1)

        ttk.Label(file_card, text="Input File:", style="Card.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 10), pady=4
        )
        ttk.Entry(
            file_card,
            textvariable=self.selected_file_var,
            state="readonly",
        ).grid(row=0, column=1, sticky="ew", pady=4)
        self.btn_select_file = ttk.Button(
            file_card,
            text="Select File...",
            command=self._on_select_file,
            style="Secondary.TButton",
        )
        self.btn_select_file.grid(row=0, column=2, padx=(10, 0), pady=4)

        ttk.Label(file_card, textvariable=self.file_info_var, style="Muted.TLabel").grid(
            row=1, column=1, columnspan=2, sticky="w", pady=(0, 4)
        )
        ttk.Label(file_card, textvariable=self.archive_info_var, style="Info.TLabel").grid(
            row=2, column=1, columnspan=2, sticky="w", pady=(0, 4)
        )

        ttk.Label(file_card, text="Output Folder:", style="Card.TLabel").grid(
            row=3, column=0, sticky="w", padx=(0, 10), pady=4
        )
        ttk.Entry(
            file_card,
            textvariable=self.output_dir_var,
        ).grid(row=3, column=1, sticky="ew", pady=4)
        self.btn_select_outdir = ttk.Button(
            file_card,
            text="Choose Folder...",
            command=self._on_select_output_dir,
            style="Secondary.TButton",
        )
        self.btn_select_outdir.grid(row=3, column=2, padx=(10, 0), pady=4)

        # 2. Compression & Encryption Settings Card
        opts_card = ttk.LabelFrame(
            self.tab_main,
            text=" 2. Algorithm, Level & Encryption ",
            style="Card.TLabelframe",
            padding=12,
        )
        opts_card.pack(fill="x", pady=(0, 10))
        opts_card.columnconfigure(1, weight=1)

        ttk.Label(opts_card, text="Algorithm:", style="Card.TLabel").grid(
            row=0, column=0, sticky="w", padx=(0, 12), pady=5
        )
        algo_combo = ttk.Combobox(
            opts_card,
            textvariable=self.algorithm_var,
            values=list(self.algo_display_to_key.keys()),
            state="readonly",
            width=30,
        )
        algo_combo.grid(row=0, column=1, sticky="w", pady=5)
        algo_combo.bind("<<ComboboxSelected>>", lambda _e: self._update_level_hint())

        ttk.Label(opts_card, text="Compression Level:", style="Card.TLabel").grid(
            row=1, column=0, sticky="w", padx=(0, 12), pady=5
        )
        level_frame = ttk.Frame(opts_card, style="Card.TFrame")
        level_frame.grid(row=1, column=1, sticky="w", pady=5)
        for lvl, label in (("low", "Low (Fast)"), ("medium", "Medium (Balanced)"), ("high", "High (Best)")):
            ttk.Radiobutton(
                level_frame,
                text=label,
                variable=self.level_var,
                value=lvl,
                command=self._update_level_hint,
                style="Card.TRadiobutton",
            ).pack(side="left", padx=(0, 16))

        ttk.Label(opts_card, textvariable=self.level_hint_var, style="Muted.TLabel").grid(
            row=2, column=1, sticky="w", pady=(0, 6)
        )

        # Encryption controls
        self.chk_encrypt = ttk.Checkbutton(
            opts_card,
            text="Enable Password Encryption (AES-256-GCM + PBKDF2)",
            variable=self.encrypt_var,
            command=self._update_password_state,
            style="Card.TCheckbutton",
        )
        self.chk_encrypt.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 4))

        ttk.Label(opts_card, text="Password:", style="Card.TLabel").grid(
            row=4, column=0, sticky="w", padx=(0, 12), pady=4
        )
        pw_frame = ttk.Frame(opts_card, style="Card.TFrame")
        pw_frame.grid(row=4, column=1, sticky="w", pady=4)

        self.entry_password = ttk.Entry(
            pw_frame,
            textvariable=self.password_var,
            show="*",
            width=32,
        )
        self.entry_password.pack(side="left")

        self.chk_show_pw = ttk.Checkbutton(
            pw_frame,
            text="Show password",
            variable=self.show_password_var,
            command=self._toggle_password_visibility,
            style="Card.TCheckbutton",
        )
        self.chk_show_pw.pack(side="left", padx=(10, 0))

        # 3. Action Buttons Row
        action_frame = ttk.Frame(self.tab_main)
        action_frame.pack(fill="x", pady=(0, 10))

        self.btn_compress = ttk.Button(
            action_frame,
            text="Compress File",
            command=self._on_compress_clicked,
            style="Primary.TButton",
        )
        self.btn_compress.pack(side="left", padx=(0, 10))

        self.btn_decompress = ttk.Button(
            action_frame,
            text="Decompress File (.fcu)",
            command=self._on_decompress_clicked,
            style="Primary.TButton",
        )
        self.btn_decompress.pack(side="left", padx=(0, 10))

        self.btn_quick_compare = ttk.Button(
            action_frame,
            text="Compare All Algorithms",
            command=self._on_compare_from_main,
            style="Secondary.TButton",
        )
        self.btn_quick_compare.pack(side="left")

        self.btn_open_folder = ttk.Button(
            action_frame,
            text="Open Output Folder",
            command=self._on_open_output_folder,
            style="Secondary.TButton",
            state="disabled",
        )
        self.btn_open_folder.pack(side="right")

        # 4. Results & Statistics Card
        stats_card = ttk.LabelFrame(
            self.tab_main,
            text=" 3. Results & Statistics ",
            style="Card.TLabelframe",
            padding=12,
        )
        stats_card.pack(fill="both", expand=True)
        for col in (1, 3):
            stats_card.columnconfigure(col, weight=1)

        stat_fields = [
            ("Operation:", "operation", 0, 0),
            ("Algorithm & Level:", "algorithm", 0, 2),
            ("Original File Size:", "original_size", 1, 0),
            ("Compressed Size:", "compressed_size", 1, 2),
            ("Space Saved (Bytes):", "space_saved", 2, 0),
            ("Compression Ratio:", "ratio", 2, 2),
            ("Space Saved (%):", "saved_pct", 3, 0),
            ("Processing Time:", "elapsed_time", 3, 2),
            ("Encryption:", "encryption", 4, 0),
            ("Output File:", "output_path", 5, 0),
        ]

        for label_text, key, r, c in stat_fields:
            ttk.Label(
                stats_card,
                text=label_text,
                style="Muted.TLabel",
            ).grid(row=r, column=c, sticky="w", padx=(0, 8), pady=4)

            span = 3 if key == "output_path" else 1
            ttk.Label(
                stats_card,
                textvariable=self.stat_vars[key],
                style="Card.TLabel",
                font=("Segoe UI", 10, "bold") if key in ("saved_pct", "ratio", "elapsed_time") else ("Segoe UI", 10),
            ).grid(row=r, column=c + 1, columnspan=span, sticky="w", padx=(0, 16), pady=4)

    def _build_compare_tab(self) -> None:
        top_card = ttk.LabelFrame(
            self.tab_compare,
            text=" Compare Huffman, LZW, and Deflate on Selected File ",
            style="Card.TLabelframe",
            padding=12,
        )
        top_card.pack(fill="x", pady=(0, 10))

        row = ttk.Frame(top_card, style="Card.TFrame")
        row.pack(fill="x")

        ttk.Label(row, text="Selected File:", style="Muted.TLabel").pack(side="left")
        ttk.Label(
            row,
            textvariable=self.selected_file_var,
            style="Card.TLabel",
            width=55,
        ).pack(side="left", padx=(8, 12))

        self.btn_run_compare = ttk.Button(
            row,
            text="Run Comparison",
            command=self._on_run_comparison,
            style="Primary.TButton",
        )
        self.btn_run_compare.pack(side="right")

        ttk.Label(
            top_card,
            text="Uses the compression level and encryption settings selected in the first tab without overwriting any files.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=(6, 0))

        # Comparison Table
        table_card = ttk.LabelFrame(
            self.tab_compare,
            text=" Benchmark Results ",
            style="Card.TLabelframe",
            padding=10,
        )
        table_card.pack(fill="x", pady=(0, 10))

        columns = (
            "algorithm",
            "level",
            "original",
            "compressed",
            "saved_bytes",
            "ratio",
            "saved_pct",
            "time",
        )
        self.compare_tree = ttk.Treeview(
            table_card,
            columns=columns,
            show="headings",
            height=4,
        )
        headers = {
            "algorithm": ("Algorithm", 160),
            "level": ("Level", 80),
            "original": ("Original Size", 120),
            "compressed": ("Compressed Size", 130),
            "saved_bytes": ("Space Saved", 120),
            "ratio": ("Ratio", 80),
            "saved_pct": ("Saved %", 85),
            "time": ("Time", 95),
        }
        for col_id, (title, width) in headers.items():
            self.compare_tree.heading(col_id, text=title)
            anchor = "w" if col_id in ("algorithm", "level") else "e"
            self.compare_tree.column(col_id, width=width, anchor=anchor)

        self.compare_tree.pack(fill="x")

        self.compare_summary_var = tk.StringVar(
            value="Click 'Run Comparison' to benchmark all three algorithms on the selected file."
        )
        ttk.Label(
            table_card,
            textvariable=self.compare_summary_var,
            style="Info.TLabel",
        ).pack(anchor="w", pady=(8, 0))

        # Visual Bar Chart Card
        chart_card = ttk.LabelFrame(
            self.tab_compare,
            text=" Size Comparison Chart (Smaller Bar = Better Compression) ",
            style="Card.TLabelframe",
            padding=10,
        )
        chart_card.pack(fill="both", expand=True)

        self.compare_canvas = tk.Canvas(
            chart_card,
            bg=BG_CARD,
            highlightthickness=0,
            height=220,
        )
        self.compare_canvas.pack(fill="both", expand=True)
        self.compare_canvas.bind("<Configure>", lambda _e: self._draw_comparison_chart())

    def _build_about_tab(self) -> None:
        about_card = ttk.LabelFrame(
            self.tab_about,
            text=" Architecture, Algorithms & Compression Levels ",
            style="Card.TLabelframe",
            padding=14,
        )
        about_card.pack(fill="both", expand=True)

        text_widget = tk.Text(
            about_card,
            wrap="word",
            bg=BG_CARD,
            fg=TEXT_PRIMARY,
            font=("Segoe UI", 10),
            relief="flat",
            padx=6,
            pady=6,
        )
        text_widget.pack(fill="both", expand=True)

        doc_text = (
            "1. Compression Algorithms\n"
            "  • Huffman Coding (from scratch): Builds an optimal prefix-free binary tree from exact "
            "byte frequencies (0–255). Frequent bytes receive shorter bit codes; rare bytes receive longer codes. "
            "Compression levels (Low/Medium/High) do not alter Huffman output because Huffman codes are already "
            "frequency-optimal for single symbols.\n\n"
            "  • LZW — Lempel-Ziv-Welch (from scratch): Builds a dynamic phrase dictionary starting from all "
            "256 single bytes and emits variable-width codes (9 bits up to max_bits). When the dictionary fills, "
            "a CLEAR code (256) resets encoder and decoder dictionaries in lockstep.\n"
            "      - Low: 12-bit max dictionary (4,096 entries) — faster, lower memory.\n"
            "      - Medium: 14-bit max dictionary (16,384 entries) — balanced.\n"
            "      - High: 16-bit max dictionary (65,536 entries) — captures longer patterns.\n\n"
            "  • Deflate (Python zlib): Combines LZ77 sliding-window matching with Huffman coding.\n"
            "      - Low: zlib level 1 (fastest).\n"
            "      - Medium: zlib level 6 (balanced default).\n"
            "      - High: zlib level 9 (maximum Deflate compression).\n\n"
            "2. Custom .fcu File Format\n"
            "  • Stores magic signature ('FCU1'), version, algorithm ID, level ID, encryption flag, "
            "original size, original filename + extension, optional 16-byte salt & 12-byte nonce, "
            "and a CRC32 payload checksum to detect corruption.\n\n"
            "3. Security (Compress First, Encrypt Afterward)\n"
            "  • Compression runs before encryption because encrypted ciphertext appears random and cannot be compressed.\n"
            "  • Keys are derived using PBKDF2-HMAC-SHA256 (200,000 iterations) with a unique random 16-byte salt.\n"
            "  • Authenticated encryption uses AES-256-GCM with a unique random 12-byte nonce, catching wrong passwords "
            "and tampering automatically."
        )
        text_widget.insert("1.0", doc_text)
        text_widget.configure(state="disabled")

    # ------------------------------------------------------------------
    # UI Event Handlers & Helpers
    # ------------------------------------------------------------------

    def _update_level_hint(self) -> None:
        algo_key = self.algo_display_to_key[self.algorithm_var.get()]
        level_key = self.level_var.get()
        hint = ALGORITHMS[algo_key]["level_descriptions"][level_key]
        self.level_hint_var.set(hint)

    def _update_password_state(self) -> None:
        if self.encrypt_var.get():
            self.entry_password.configure(state="normal")
            self.chk_show_pw.configure(state="normal")
        else:
            self.entry_password.configure(state="disabled")
            self.chk_show_pw.configure(state="disabled")

    def _toggle_password_visibility(self) -> None:
        self.entry_password.configure(show="" if self.show_password_var.get() else "*")

    def _on_select_file(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select a file to compress or decompress",
            filetypes=[
                ("All Files", "*.*"),
                ("Compressed Utility Files", "*.fcu"),
                ("Documents", "*.txt *.pdf *.docx *.csv"),
                ("Images & Archives", "*.png *.jpg *.jpeg *.zip"),
            ],
        )
        if not file_path:
            return

        path = Path(file_path)
        self.selected_file_var.set(str(path))
        size_bytes = path.stat().st_size
        self.file_info_var.set(
            f"Selected: {path.name}  •  Size: {format_bytes(size_bytes)}"
        )

        if not self.output_dir_customized or not self.output_dir_var.get().strip():
            self.output_dir_var.set(str(path.parent))

        self._inspect_if_archive(path)
        self.status_var.set(f"Loaded '{path.name}' ({format_bytes(size_bytes)}).")

    def _inspect_if_archive(self, path: Path) -> None:
        if path.suffix.lower() != COMPRESSED_EXTENSION:
            self.archive_info_var.set("")
            return

        try:
            header: FileHeader = inspect_compressed_file(path)
            algo_name = self.algo_key_to_display.get(
                header.algorithm_key, header.algorithm_key
            )
            enc_label = "Yes (AES-256-GCM)" if header.is_encrypted else "No"
            self.archive_info_var.set(
                f".fcu Archive Metadata → Original: {header.original_filename} "
                f"({format_bytes(header.original_size)})  |  Algorithm: {algo_name} "
                f"({header.level.title()})  |  Encrypted: {enc_label}"
            )
            if header.is_encrypted:
                self.encrypt_var.set(True)
                self._update_password_state()
        except (FileFormatError, FileHandlerError) as exc:
            self.archive_info_var.set(f".fcu inspection warning: {exc}")

    def _on_select_output_dir(self) -> None:
        initial = self.output_dir_var.get().strip() or str(Path.home())
        chosen = filedialog.askdirectory(
            title="Select output folder",
            initialdir=initial if Path(initial).exists() else str(Path.home()),
        )
        if chosen:
            self.output_dir_var.set(chosen)
            self.output_dir_customized = True

    def _on_open_output_folder(self) -> None:
        if not self.last_output_dir or not Path(self.last_output_dir).exists():
            return
        try:
            if sys.platform.startswith("win"):
                os.startfile(self.last_output_dir)  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", self.last_output_dir])
            else:
                subprocess.Popen(["xdg-open", self.last_output_dir])
        except OSError as exc:
            messagebox.showerror("Error", f"Could not open folder:\n{exc}")

    def _set_busy(self, busy: bool) -> None:
        self.is_busy = busy
        state = "disabled" if busy else "normal"
        for btn in (
            self.btn_select_file,
            self.btn_select_outdir,
            self.btn_compress,
            self.btn_decompress,
            self.btn_quick_compare,
            self.btn_run_compare,
        ):
            btn.configure(state=state)

    def _run_in_background(
        self,
        worker: Callable[[Callable[[int, str], None]], object],
        on_success: Callable[[object], None],
    ) -> None:
        if self.is_busy:
            return
        self._set_busy(True)
        self.progress_var.set(0)

        def progress_cb(percent: int, message: str) -> None:
            self.root.after(0, lambda: self._update_progress(percent, message))

        def target() -> None:
            try:
                result = worker(progress_cb)
                self.root.after(0, lambda: self._handle_success(result, on_success))
            except Exception as exc:
                self.root.after(0, lambda err=exc: self._handle_error(err))

        threading.Thread(target=target, daemon=True).start()

    def _update_progress(self, percent: int, message: str) -> None:
        self.progress_var.set(percent)
        self.status_var.set(message)

    def _handle_success(self, result: object, on_success: Callable[[object], None]) -> None:
        self._set_busy(False)
        on_success(result)

    def _handle_error(self, exc: Exception) -> None:
        self._set_busy(False)
        self.progress_var.set(0)
        self.status_var.set(f"Error: {exc}")

        if isinstance(exc, InvalidPasswordError):
            title = "Authentication Failed"
        elif isinstance(exc, (CorruptedFileError, UnsupportedAlgorithmError, FileFormatError)):
            title = "Invalid or Corrupted File"
        elif isinstance(exc, (FileNotFoundCustomError, InvalidPathError, FileHandlerError)):
            title = "File or Path Error"
        elif isinstance(exc, EncryptionError):
            title = "Encryption Error"
        else:
            title = "Operation Failed"

        messagebox.showerror(title, str(exc))

    # ------------------------------------------------------------------
    # Compression, Decompression & Comparison Actions
    # ------------------------------------------------------------------

    def _on_compress_clicked(self) -> None:
        in_file = self.selected_file_var.get().strip()
        out_dir = self.output_dir_var.get().strip()
        algo_key = self.algo_display_to_key[self.algorithm_var.get()]
        level = self.level_var.get()
        encrypt = self.encrypt_var.get()
        password = self.password_var.get()

        if encrypt and not password:
            messagebox.showwarning(
                "Password Required",
                "Please enter a password because encryption is enabled.",
            )
            self.entry_password.focus_set()
            return

        def worker(cb: Callable[[int, str], None]) -> CompressionStats:
            return compress_file(
                input_path=in_file,
                output_dir=out_dir,
                algorithm_key=algo_key,
                level=level,
                encrypt=encrypt,
                password=password,
                progress_callback=cb,
            )

        self._run_in_background(worker, self._display_compression_stats)

    def _display_compression_stats(self, result: object) -> None:
        assert isinstance(result, CompressionStats)
        self.stat_vars["operation"].set("Compression")
        self.stat_vars["algorithm"].set(f"{result.algorithm_name} ({result.level.title()})")
        self.stat_vars["encryption"].set("AES-256-GCM" if result.encrypted else "None")
        self.stat_vars["original_size"].set(format_bytes(result.original_size))
        self.stat_vars["compressed_size"].set(format_bytes(result.compressed_size))
        self.stat_vars["space_saved"].set(format_bytes(result.space_saved_bytes))
        self.stat_vars["ratio"].set(f"{result.compression_ratio:.2f} : 1")
        self.stat_vars["saved_pct"].set(f"{result.space_saved_percent:.2f}%")
        self.stat_vars["elapsed_time"].set(format_duration(result.compression_time_sec))
        self.stat_vars["output_path"].set(result.output_path)

        self.last_output_dir = str(Path(result.output_path).parent)
        self.btn_open_folder.configure(state="normal")
        self.status_var.set(
            f"Compressed successfully → {Path(result.output_path).name} "
            f"({result.space_saved_percent:.1f}% saved in {format_duration(result.compression_time_sec)})"
        )

    def _on_decompress_clicked(self) -> None:
        in_file = self.selected_file_var.get().strip()
        out_dir = self.output_dir_var.get().strip()
        password = self.password_var.get()

        def worker(cb: Callable[[int, str], None]) -> DecompressionStats:
            return decompress_file(
                input_path=in_file,
                output_dir=out_dir,
                password=password,
                progress_callback=cb,
            )

        self._run_in_background(worker, self._display_decompression_stats)

    def _display_decompression_stats(self, result: object) -> None:
        assert isinstance(result, DecompressionStats)
        self.stat_vars["operation"].set("Decompression")
        self.stat_vars["algorithm"].set(f"{result.algorithm_name} ({result.level.title()})")
        self.stat_vars["encryption"].set("AES-256-GCM (Verified)" if result.encrypted else "None")
        self.stat_vars["original_size"].set(format_bytes(result.restored_size))
        self.stat_vars["compressed_size"].set(format_bytes(result.compressed_size))
        self.stat_vars["space_saved"].set("—")
        self.stat_vars["ratio"].set("—")
        self.stat_vars["saved_pct"].set("—")
        self.stat_vars["elapsed_time"].set(format_duration(result.decompression_time_sec))
        self.stat_vars["output_path"].set(result.output_path)

        self.last_output_dir = str(Path(result.output_path).parent)
        self.btn_open_folder.configure(state="normal")
        self.status_var.set(
            f"Decompressed '{result.original_filename}' → {Path(result.output_path).name} "
            f"in {format_duration(result.decompression_time_sec)}"
        )

    def _on_compare_from_main(self) -> None:
        self.notebook.select(self.tab_compare)
        self._on_run_comparison()

    def _on_run_comparison(self) -> None:
        in_file = self.selected_file_var.get().strip()
        level = self.level_var.get()
        encrypt = self.encrypt_var.get()
        password = self.password_var.get()

        if encrypt and not password:
            messagebox.showwarning(
                "Password Required",
                "Please enter a password (or uncheck encryption) before running comparison.",
            )
            self.notebook.select(self.tab_main)
            self.entry_password.focus_set()
            return

        def worker(cb: Callable[[int, str], None]) -> List[CompressionStats]:
            return compare_algorithms(
                input_path=in_file,
                level=level,
                encrypt=encrypt,
                password=password,
                progress_callback=cb,
            )

        self._run_in_background(worker, self._display_comparison_results)

    def _display_comparison_results(self, result: object) -> None:
        assert isinstance(result, list)
        self.comparison_results = result

        for item in self.compare_tree.get_children():
            self.compare_tree.delete(item)

        if not result:
            return

        best = min(result, key=lambda s: s.compressed_size)
        fastest = min(result, key=lambda s: s.compression_time_sec)

        for stats in result:
            name_label = stats.algorithm_name
            if stats.algorithm_key == best.algorithm_key:
                name_label += " ★"
            self.compare_tree.insert(
                "",
                "end",
                values=(
                    name_label,
                    stats.level.title(),
                    format_bytes(stats.original_size),
                    format_bytes(stats.compressed_size),
                    format_bytes(stats.space_saved_bytes),
                    f"{stats.compression_ratio:.2f}:1",
                    f"{stats.space_saved_percent:.2f}%",
                    format_duration(stats.compression_time_sec),
                ),
            )

        self.compare_summary_var.set(
            f"★ Smallest size: {best.algorithm_name} ({format_bytes(best.compressed_size)}, "
            f"{best.space_saved_percent:.2f}% saved)  |  Fastest: {fastest.algorithm_name} "
            f"({format_duration(fastest.compression_time_sec)})"
        )
        self._draw_comparison_chart()
        self.status_var.set("Algorithm comparison finished.")

    def _draw_comparison_chart(self) -> None:
        canvas = self.compare_canvas
        canvas.delete("all")

        if not self.comparison_results:
            canvas.create_text(
                canvas.winfo_width() / 2 or 300,
                100,
                text="Run a comparison to visualize compressed file sizes.",
                fill=TEXT_MUTED,
                font=("Segoe UI", 10),
            )
            return

        width = max(canvas.winfo_width(), 520)
        height = max(canvas.winfo_height(), 200)

        bars = [("Original File", self.comparison_results[0].original_size, "#64748B")]
        palette = {
            "huffman": ACCENT_BLUE,
            "lzw": ACCENT_TEAL,
            "deflate": ACCENT_AMBER,
        }
        for stats in self.comparison_results:
            bars.append(
                (
                    stats.algorithm_name,
                    stats.compressed_size,
                    palette.get(stats.algorithm_key, ACCENT_BLUE),
                )
            )

        max_val = max((val for _, val, _ in bars), default=1)
        if max_val == 0:
            max_val = 1

        left_pad = 175
        right_pad = 155
        top_pad = 22
        usable_w = max(width - left_pad - right_pad, 100)
        row_h = min(40, (height - top_pad - 16) // len(bars))
        bar_h = max(18, row_h - 14)

        for idx, (label, val, color) in enumerate(bars):
            y0 = top_pad + idx * row_h
            y1 = y0 + bar_h
            bar_w = max(4, int((val / max_val) * usable_w)) if val > 0 else 2

            canvas.create_text(
                left_pad - 12,
                (y0 + y1) / 2,
                text=label,
                anchor="e",
                fill=TEXT_PRIMARY,
                font=("Segoe UI", 9, "bold"),
            )
            canvas.create_rectangle(
                left_pad,
                y0,
                left_pad + bar_w,
                y1,
                fill=color,
                outline="",
            )
            canvas.create_text(
                left_pad + bar_w + 8,
                (y0 + y1) / 2,
                text=format_bytes(val),
                anchor="w",
                fill=TEXT_MUTED,
                font=("Segoe UI", 9),
            )


def run_app() -> None:
    """Launch the Tkinter File Compression Utility application."""
    root = tk.Tk()
    FileCompressionApp(root)
    root.mainloop()
