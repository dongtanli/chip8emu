import json
import sys
from pathlib import Path

LINE_MIN = 90
BRANCH_MIN = 85
COVERAGE_FILE = Path("coverage.json")


def main() -> None:
    if not COVERAGE_FILE.exists():
        print(f"ERROR: {COVERAGE_FILE} not found. Run pytest first.", file=sys.stderr)
        sys.exit(1)

    data = json.loads(COVERAGE_FILE.read_text())
    totals = data.get("totals", {})

    line_pct = totals.get("percent_covered", 0.0)
    branch_pct = totals.get("percent_covered_branches", line_pct)

    failures: list[str] = []

    if line_pct < LINE_MIN:
        failures.append(f"  Line: {line_pct:.1f}% < {LINE_MIN}%")
    if branch_pct < BRANCH_MIN:
        failures.append(f"  Branch: {branch_pct:.1f}% < {BRANCH_MIN}%")

    if failures:
        print(f"COVERAGE GATE FAILED:")
        for f in failures:
            print(f)
        sys.exit(1)

    print(f"COVERAGE GATE PASSED: line={line_pct:.1f}%, branch={branch_pct:.1f}%")


if __name__ == "__main__":
    main()
