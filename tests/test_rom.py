import os
from unittest.mock import patch

import pytest

from chip8.contracts import MAX_ROM_SIZE
from chip8.rom import load_rom, resolve_path, validate


class TestValidate:
    def test_accepts_valid_size(self):
        data = bytes([0x00] * 256)
        validate(data)

    def test_accepts_max_size(self):
        data = bytes([0x00] * MAX_ROM_SIZE)
        validate(data)

    def test_accepts_binary_first_byte_lt_0x20(self):
        data = bytes([0x00]) + bytes(255)
        validate(data)

    def test_accepts_binary_first_byte_gt_0x7e(self):
        data = bytes([0xA2]) + bytes(255)
        validate(data)

    def test_rejects_oversized(self):
        data = bytes([0x00] * (MAX_ROM_SIZE + 1))
        with pytest.raises(ValueError, match="exceeds"):
            validate(data)

    def test_rejects_empty(self):
        data = b""
        with pytest.raises(ValueError, match="empty"):
            validate(data)

    def test_accepts_binary_first_byte_in_ascii_range(self):
        data = bytes([0x6A, 0x80]) + bytes(254)
        validate(data)

    def test_rejects_text_file_low_boundary(self):
        data = bytes([0x20] * 256)
        with pytest.raises(ValueError, match="text"):
            validate(data)

    def test_rejects_text_file_high_boundary(self):
        data = bytes([0x7E] * 256)
        with pytest.raises(ValueError, match="text"):
            validate(data)

    def test_rejects_text_file_mid_range(self):
        data = bytes([0x41] * 256)
        with pytest.raises(ValueError, match="text"):
            validate(data)


class TestResolvePath:
    def test_cli_path_returns_directly(self, tmp_path):
        rom_file = tmp_path / "test.ch8"
        rom_file.write_bytes(bytes([0x00] * 100))
        result = resolve_path(str(rom_file))
        assert result == str(rom_file)

    def test_cli_path_missing_raises(self):
        with pytest.raises(FileNotFoundError):
            resolve_path("/nonexistent/path.rom")

    def test_real_rom_resolves(self):
        rom_path = os.path.join(os.path.dirname(__file__), "..", "rom", "TETRIS")
        resolved = resolve_path(rom_path)
        assert os.path.isfile(resolved)

    @patch("chip8.rom._tkinter_available", False)
    def test_no_arg_without_tkinter_raises(self):
        with pytest.raises(FileNotFoundError):
            resolve_path(None)

    @patch("chip8.rom._tkinter_available", True)
    @patch("chip8.rom.filedialog")
    @patch("chip8.rom._tk")
    def test_no_arg_with_tkinter_returns_path(self, mock_tk, mock_filedialog):
        mock_filedialog.askopenfilename.return_value = "/tmp/test.ch8"
        result = resolve_path(None)
        assert result == "/tmp/test.ch8"

    @patch("chip8.rom._tkinter_available", True)
    @patch("chip8.rom.filedialog")
    @patch("chip8.rom._tk")
    def test_tkinter_cancel_raises(self, mock_tk, mock_filedialog):
        mock_filedialog.askopenfilename.return_value = ""
        with pytest.raises(FileNotFoundError):
            resolve_path(None)


class TestLoadRom:
    def test_loads_valid_rom(self, tmp_path):
        rom_data = bytes([0x00] * 100)
        rom_file = tmp_path / "valid.ch8"
        rom_file.write_bytes(rom_data)
        data, path = load_rom(str(rom_file))
        assert isinstance(data, bytearray)
        assert len(data) == 100
        assert path == str(rom_file)

    def test_loads_max_size_rom(self, tmp_path):
        rom_data = bytes([0x00] * MAX_ROM_SIZE)
        rom_file = tmp_path / "max.ch8"
        rom_file.write_bytes(rom_data)
        data, _ = load_rom(str(rom_file))
        assert len(data) == MAX_ROM_SIZE

    def test_oversized_rom_raises(self, tmp_path):
        rom_data = bytes([0x00] * (MAX_ROM_SIZE + 1))
        rom_file = tmp_path / "big.ch8"
        rom_file.write_bytes(rom_data)
        with pytest.raises(ValueError):
            load_rom(str(rom_file))

    def test_missing_file_raises(self):
        with pytest.raises(FileNotFoundError):
            load_rom("/nonexistent/file.rom")

    def test_empty_file_raises(self, tmp_path):
        rom_file = tmp_path / "empty.ch8"
        rom_file.write_bytes(b"")
        with pytest.raises(ValueError):
            load_rom(str(rom_file))

    def test_text_file_raises(self, tmp_path):
        rom_file = tmp_path / "text.ch8"
        rom_file.write_bytes(b"Hello, this is a text file\n")
        with pytest.raises(ValueError):
            load_rom(str(rom_file))

    def test_loads_real_rom_tetris(self):
        rom_path = os.path.join(os.path.dirname(__file__), "..", "rom", "TETRIS")
        data, path = load_rom(rom_path)
        assert isinstance(data, bytearray)
        assert len(data) > 0
        assert len(data) <= MAX_ROM_SIZE
        assert os.path.abspath(rom_path) == os.path.abspath(path) or path.endswith("TETRIS")

    def test_loads_real_rom_pong(self):
        rom_path = os.path.join(os.path.dirname(__file__), "..", "rom", "PONG")
        data, _ = load_rom(rom_path)
        assert isinstance(data, bytearray)
        assert len(data) > 0
        assert len(data) <= MAX_ROM_SIZE

    def test_loads_real_rom_brix(self):
        rom_path = os.path.join(os.path.dirname(__file__), "..", "rom", "BRIX")
        data, _ = load_rom(rom_path)
        assert isinstance(data, bytearray)
        assert len(data) > 0
        assert len(data) <= MAX_ROM_SIZE
