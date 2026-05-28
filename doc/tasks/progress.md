# Chip-8 Emulator — Progress Tracker

## Project Info

| Field | Value |
|-------|-------|
| Name | chip8 |
| Python | 3.10.20 |
| Stack | pygame 2.6.1 + uv |
| Source | `src/chip8/` (8 modules) |
| Tests | `tests/` (7 files) |
| Gate | ruff + mypy + pytest-cov (line≥90%, branch≥85%) |

## Document Manifest

| Document | File | Status |
|----------|------|--------|
| Proposal | `doc/proposal.md` | ✅ done |
| High-Level Design | `doc/high-level-design.md` | ✅ done |
| Detailed Design | `doc/detailed-design.md` | ✅ done |
| Contracts | `src/chip8/contracts.py` | ✅ exists |

## Module Progress

| # | Module | Phase | Test File | Status | Gate |
|---|--------|-------|-----------|--------|------|
| 0 | contracts | 1 | — | ✅ EXISTS | — |
| 1 | rom | 2 | `test_rom.py` | ⬜ pending | ⬜ |
| 2 | display | 3 | `test_display.py` | ⬜ pending | ⬜ |
| 3 | cpu | 4+5 | `test_cpu.py` | ⬜ pending | ⬜ |
| 4 | timer | 6 | `test_timer.py` | ⬜ pending | ⬜ |
| 5 | input | 7 | `test_input.py` | ⬜ pending | ⬜ |
| 6 | audio | 8 | `test_audio.py` | ⬜ pending | ⬜ |
| 7 | emulator | 9 | `test_emulator.py` | ⬜ pending | ⬜ |
| 8 | tests | 10 | — | ⬜ pending | ⬜ |

**Legend:** ✅=done ⬜=pending 🔄=in-progress ❌=blocked

## Gate Status

| Gate | Command | Status |
|------|---------|--------|
| ruff check | `ruff check src/chip8` | ⬜ |
| ruff format | `ruff format --check src/chip8` | ⬜ |
| mypy | `mypy src/chip8` | ⬜ |
| pytest --cov | `pytest --cache-clear` | ⬜ |
| coverage | `python scripts/check_coverage.py` | ⬜ |
| CI unified | `python scripts/ci_gate.py` | ⬜ |

## Statistics

| Metric | Current | Target |
|--------|---------|--------|
| Modules complete | 0 / 7 | 7 |
| Tests pass | 0 | all |
| Line coverage | 0% | ≥90% |
| Branch coverage | 0% | ≥85% |

## Change Log

| Date | Author | Change |
|------|--------|--------|
| 2026-05-26 | human | Project initialized, all design docs complete |
