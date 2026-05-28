from __future__ import annotations

import os

from chip8.contracts import MAX_ROM_SIZE

try:
    import tkinter as _tk
    from tkinter import filedialog

    _tkinter_available = True
except ImportError:
    _tkinter_available = False
    filedialog = None  # type: ignore[assignment]


def resolve_path(arg_path: str | None) -> str:
    if arg_path:
        if not os.path.isfile(arg_path):
            raise FileNotFoundError(f"ROM file not found: {arg_path}")
        return arg_path

    if not _tkinter_available:
        raise FileNotFoundError("No ROM path provided and tkinter is not available")

    root = _tk.Tk()
    root.withdraw()
    try:
        path: str = filedialog.askopenfilename(
            filetypes=[("CHIP-8 ROM", "*.ch8"), ("All Files", "*.*")]
        )
        if not path:
            raise FileNotFoundError("No ROM file selected")
        return path
    finally:
        root.destroy()


_ASCII_TEXT_RANGE = frozenset(range(0x20, 0x7F)) | {0x09, 0x0A, 0x0D}


def validate(data: bytes) -> None:
    if len(data) == 0:
        raise ValueError("ROM data is empty")
    if all(b in _ASCII_TEXT_RANGE for b in data):
        raise ValueError("ROM data appears to be a text file")
    if len(data) > MAX_ROM_SIZE:
        raise ValueError(f"ROM size {len(data)} exceeds maximum {MAX_ROM_SIZE} bytes")


def load_rom(arg_path: str | None = None) -> tuple[bytearray, str]:
    path = resolve_path(arg_path)
    with open(path, "rb") as f:
        data = f.read()
    validate(data)
    return bytearray(data), path
