from __future__ import annotations

import argparse
import sys

from chip8 import emulator, rom


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="chip8",
        description="CHIP-8 Emulator",
    )
    parser.add_argument(
        "rom",
        nargs="?",
        default=None,
        help="Path to CHIP-8 ROM file. If omitted, a file dialog will open.",
    )
    args = parser.parse_args(argv)

    try:
        rom_data, rom_path = rom.load_rom(args.rom)
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    state = emulator.init(rom_data, rom_path)
    emulator.run(state)


if __name__ == "__main__":
    main()
