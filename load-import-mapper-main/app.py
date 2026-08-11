"""
app.py
------
Tkinter UI for the FedEx Load Import Mapper.
Double-click the exe to launch — no command line needed.

Layout:
  - Input files list (multi-select from FedEx Raw Files by default)
  - Output folder picker (defaults to FedEx Converted next to exe)
  - Run button
  - Scrolling log window
"""

from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

# ---------------------------------------------------------------------------
# Resolve base directory — works both for .py and PyInstaller .exe
# ---------------------------------------------------------------------------
if getattr(sys, "frozen", False):
    # Running as compiled exe
    BASE_DIR = Path(sys.executable).parent
else:
    # Running as .py script
    BASE_DIR = Path(__file__).parent

DEFAULT_INPUT_DIR  = BASE_DIR / "FedEx Raw Files"
DEFAULT_OUTPUT_DIR = BASE_DIR / "FedEx Converted"

# Ensure default output folder exists
DEFAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# Import mapper (works whether running as script or exe)
# ---------------------------------------------------------------------------
sys.path.insert(0, str(BASE_DIR))
from mappers.fedex_mapper import FedExMapper


# ---------------------------------------------------------------------------
# Logging → UI log window
# ---------------------------------------------------------------------------

class TextHandler(logging.Handler):
    """Redirect log records to a Tkinter ScrolledText widget."""

    def __init__(self, widget: scrolledtext.ScrolledText) -> None:
        super().__init__()
        self.widget = widget

    def emit(self, record: logging.LogRecord) -> None:
        msg = self.format(record) + "\n"
        self.widget.after(0, self._append, msg, record.levelno)

    def _append(self, msg: str, level: int) -> None:
        tag = "warn" if level >= logging.WARNING else "info"
        self.widget.configure(state="normal")
        self.widget.insert(tk.END, msg, tag)
        self.widget.see(tk.END)
        self.widget.configure(state="disabled")


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("FedEx Load Import Mapper")
        self.resizable(True, True)
        self.minsize(700, 520)
        self._selected_files: list[Path] = []
        self._build_ui()
        self._setup_logging()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 5}

        # ── Title ────────────────────────────────────────────────────────
        tk.Label(
            self,
            text="FedEx Load Import Mapper",
            font=("Segoe UI", 14, "bold"),
        ).pack(**pad, anchor="w")

        tk.Label(
            self,
            text="Convert FedEx invoice files to ProShip load import format.",
            font=("Segoe UI", 9),
            fg="#555555",
        ).pack(padx=10, pady=(0, 8), anchor="w")

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=10)

        # ── Input files ──────────────────────────────────────────────────
        frm_input = tk.Frame(self)
        frm_input.pack(fill="x", **pad)

        tk.Label(frm_input, text="Invoice Files:", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        tk.Label(
            frm_input,
            text="Select one or more FedEx invoice files (.xlsx)",
            font=("Segoe UI", 8),
            fg="#777777",
        ).grid(row=1, column=0, sticky="w")

        self._file_listbox = tk.Listbox(
            frm_input,
            height=5,
            selectmode=tk.EXTENDED,
            font=("Segoe UI", 9),
            activestyle="none",
        )
        self._file_listbox.grid(row=2, column=0, sticky="ew", pady=(4, 0))
        frm_input.columnconfigure(0, weight=1)

        btn_frame = tk.Frame(frm_input)
        btn_frame.grid(row=2, column=1, sticky="n", padx=(6, 0), pady=(4, 0))
        ttk.Button(btn_frame, text="Add Files…",   command=self._add_files).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Remove Selected", command=self._remove_files).pack(fill="x", pady=2)
        ttk.Button(btn_frame, text="Clear All",    command=self._clear_files).pack(fill="x", pady=2)

        # ── Output folder ────────────────────────────────────────────────
        frm_out = tk.Frame(self)
        frm_out.pack(fill="x", **pad)

        tk.Label(frm_out, text="Output Folder:", font=("Segoe UI", 9, "bold")).grid(
            row=0, column=0, sticky="w", columnspan=2
        )

        self._output_var = tk.StringVar(value=str(DEFAULT_OUTPUT_DIR))
        tk.Entry(frm_out, textvariable=self._output_var, font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky="ew", pady=(4, 0)
        )
        ttk.Button(frm_out, text="Browse…", command=self._browse_output).grid(
            row=1, column=1, padx=(6, 0), pady=(4, 0)
        )
        frm_out.columnconfigure(0, weight=1)

        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=10, pady=6)

        # ── Run button ───────────────────────────────────────────────────
        btn_row = tk.Frame(self)
        btn_row.pack(fill="x", padx=10, pady=(0, 6))

        self._run_btn = ttk.Button(
            btn_row,
            text="▶  Run",
            command=self._run,
            style="Accent.TButton",
        )
        self._run_btn.pack(side="left")

        self._status_label = tk.Label(
            btn_row, text="", font=("Segoe UI", 9), fg="#333333"
        )
        self._status_label.pack(side="left", padx=12)

        # ── Log window ───────────────────────────────────────────────────
        tk.Label(self, text="Log:", font=("Segoe UI", 9, "bold")).pack(
            anchor="w", padx=10
        )
        self._log = scrolledtext.ScrolledText(
            self,
            state="disabled",
            height=12,
            font=("Consolas", 8),
            wrap="word",
            bg="#1e1e1e",
            fg="#d4d4d4",
        )
        self._log.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._log.tag_configure("warn", foreground="#f0ad4e")
        self._log.tag_configure("info", foreground="#d4d4d4")

    # ------------------------------------------------------------------
    # Logging setup
    # ------------------------------------------------------------------

    def _setup_logging(self) -> None:
        handler = TextHandler(self._log)
        handler.setFormatter(logging.Formatter("%(levelname)-8s  %(message)s"))
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        root_logger.addHandler(handler)

    # ------------------------------------------------------------------
    # File list management
    # ------------------------------------------------------------------

    def _add_files(self) -> None:
        initial = str(DEFAULT_INPUT_DIR) if DEFAULT_INPUT_DIR.exists() else str(BASE_DIR)
        paths = filedialog.askopenfilenames(
            title="Select FedEx invoice files",
            initialdir=initial,
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
        )
        for p in paths:
            path = Path(p)
            if path not in self._selected_files:
                self._selected_files.append(path)
                self._file_listbox.insert(tk.END, path.name)

    def _remove_files(self) -> None:
        selected = list(self._file_listbox.curselection())
        for i in reversed(selected):
            self._file_listbox.delete(i)
            self._selected_files.pop(i)

    def _clear_files(self) -> None:
        self._file_listbox.delete(0, tk.END)
        self._selected_files.clear()

    def _browse_output(self) -> None:
        folder = filedialog.askdirectory(
            title="Select output folder",
            initialdir=self._output_var.get(),
        )
        if folder:
            self._output_var.set(folder)

    # ------------------------------------------------------------------
    # Run
    # ------------------------------------------------------------------

    def _run(self) -> None:
        if not self._selected_files:
            messagebox.showwarning("No files", "Please add at least one invoice file.")
            return

        output_dir = Path(self._output_var.get())
        if not output_dir.exists():
            try:
                output_dir.mkdir(parents=True)
            except Exception as e:
                messagebox.showerror("Output folder error", str(e))
                return

        self._run_btn.configure(state="disabled")
        self._status_label.configure(text="Running…")

        # Run in background thread so UI stays responsive
        thread = threading.Thread(
            target=self._run_thread,
            args=(list(self._selected_files), output_dir),
            daemon=True,
        )
        thread.start()

    def _run_thread(self, files: list[Path], output_dir: Path) -> None:
        import pandas as pd
        from datetime import datetime
        logger = logging.getLogger(__name__)
        total   = len(files)
        success = 0
        failed  = 0
        frames  = []

        for i, path in enumerate(files, 1):
            logger.info("─" * 50)
            logger.info("[%d/%d] Processing: %s", i, total, path.name)
            try:
                mapper = FedExMapper(path)
                # Run through load/filter/transform but don't write yet
                raw      = mapper._load()
                filtered = mapper._filter(raw)
                result   = mapper.transform(filtered)
                from utils.constants import LOAD_IMPORT_COLUMNS
                for col in LOAD_IMPORT_COLUMNS:
                    if col not in result.columns:
                        result[col] = ""
                result = result[LOAD_IMPORT_COLUMNS]
                frames.append(result)
                logger.info("✓  %d rows processed", len(result))
                success += 1
            except Exception as exc:
                logger.warning("✗  Failed: %s — %s", path.name, exc)
                failed += 1

        if frames:
            combined = pd.concat(frames, ignore_index=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            if total == 1:
                out_name = f"{files[0].stem}_FEDEX_load_import.csv"
            else:
                out_name = f"FedEx_Combined_{timestamp}_load_import.csv"
            out_path = output_dir / out_name
            combined.to_csv(out_path, index=False)
            logger.info("─" * 50)
            logger.info(
                "Combined %d rows into → %s", len(combined), out_name
            )

        logger.info("─" * 50)
        logger.info(
            "Finished: %d succeeded, %d failed  |  Output → %s",
            success, failed, output_dir,
        )

        # Update UI from main thread
        self.after(0, self._on_done, success, failed)

    def _on_done(self, success: int, failed: int) -> None:
        self._run_btn.configure(state="normal")
        status = f"✓ {success} converted"
        if failed:
            status += f"  ✗ {failed} failed"
        self._status_label.configure(text=status)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = App()
    app.mainloop()
