import subprocess
import sys

STEPS = [
    ("ruff check", ["ruff", "check", "src/chip8"]),
    ("ruff format", ["ruff", "format", "--check", "src/chip8"]),
    ("mypy", ["mypy", "src/chip8"]),
    ("pytest --cov", ["pytest", "--cache-clear"]),
    ("coverage gate", ["python", "scripts/check_coverage.py"]),
]


def run_step(name: str, args: list[str]) -> bool:
    result = subprocess.run(
        args, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if result.returncode != 0:
        print(f"[FAIL] {name}")
        print(result.stdout)
        print(result.stderr)
        return False
    print(f"[PASS] {name}")
    return True


def main() -> None:
    failed = False
    for name, args in STEPS:
        if not run_step(name, args):
            failed = True
            break
    if failed:
        sys.exit(1)
    print("\nALL GATES PASSED")


if __name__ == "__main__":
    main()
