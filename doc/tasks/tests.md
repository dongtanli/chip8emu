# tests/ — Task List

## Module Overview

Unit test suite for all 7 modules. Each test file constructs its own
`EmulatorState` locally — no inter-module test dependencies.

**Test files:**

| File | Module | Key Assertions |
|------|--------|----------------|
| `test_rom.py` | rom | size validation, CLI/tkinter path resolution |
| `test_display.py` | display | rect calls, color correctness, error overlay |
| `test_cpu.py` | cpu | 35 opcodes with known input→output pairs |
| `test_timer.py` | timer | drift accumulation, decrement thresholds |
| `test_input.py` | input | key mapping, debounce window |
| `test_audio.py` | audio | play/stop transitions |
| `test_emulator.py` | emulator | init state, pause flag, reset flow |

---

## Task Checklist

### T1: `test_rom.py` — 4 tests

- [ ] `test_validate_accepts_valid_size` — 3584 bytes → no error
- [ ] `test_validate_rejects_oversized` — 3585 bytes → ValueError
- [ ] `test_resolve_path_cli` — valid CLI path returned directly
- [ ] `test_resolve_path_cli_missing` — invalid CLI path → FileNotFoundError

### T2: `test_display.py` — 4 tests

- [ ] `test_all_pixels_off` — 0 rect calls for COLOR_PALETTE_ON, 2048 for OFF
- [ ] `test_one_pixel_on` — single rect at correct (x*10, y*10) coords
- [ ] `test_error_overlay` — non-empty error_msg triggers font.render + blit
- [ ] `test_no_flicker_on_render` — rect positions are stable across calls

### T3: `test_cpu.py` — 35+ tests (one per opcode minimum)

- [ ] `test_00E0_cls` — all display_buffer False after execution
- [ ] `test_00EE_ret` — PC restored from stack[SP-1]
- [ ] `test_1NNN_jp` — PC = NNN
- [ ] `test_2NNN_call` — PC = NNN, stack[SP] = old PC
- [ ] `test_3XNN_se_vx_byte` — equal: PC+=2, not equal: no skip
- [ ] `test_4XNN_sne_vx_byte` — not equal: PC+=2, equal: no skip
- [ ] `test_5XY0_se_vx_vy` — equal regs: PC+=2
- [ ] `test_6XNN_ld_vx_byte` — Vx = NN
- [ ] `test_7XNN_add_vx_byte` — Vx = (Vx+NN) & 0xFF
- [ ] `test_8XY0_ld_vx_vy` — Vx = Vy
- [ ] `test_8XY1_or` — Vx |= Vy
- [ ] `test_8XY2_and` — Vx &= Vy
- [ ] `test_8XY3_xor` — Vx ^= Vy
- [ ] `test_8XY4_add_vx_vy` — Vx += Vy; VF on carry
- [ ] `test_8XY5_sub_vx_vy` — Vx -= Vy; VF on no borrow
- [ ] `test_8XY6_shr_modern` — VF = LSB; Vx >>= 1; ignores Vy
- [ ] `test_8XY7_subn` — Vx = Vy - Vx; VF on no borrow
- [ ] `test_8XYE_shl_modern` — VF = MSB; Vx <<= 1; ignores Vy
- [ ] `test_9XY0_sne_vx_vy` — not equal: PC+=2
- [ ] `test_ANNN_ld_i` — I = NNN
- [ ] `test_BNNN_jp_v0_modern` — PC = NNN + V[0]
- [ ] `test_CXNN_rnd` — Vx = (random & NN); random in [0,255]
- [ ] `test_DXYN_drw` — sprite draws; VF on collision
- [ ] `test_EX9E_skp` — if key pressed: PC+=2
- [ ] `test_EXA1_sknp` — if key not pressed: PC+=2
- [ ] `test_FX07_ld_vx_dt` — Vx = delay_timer
- [ ] `test_FX0A_ld_vx_k` — sets wait_key=True, wait_key_reg=X; PC unchanged (non-blocking, emulator resolves)
- [ ] `test_FX15_ld_dt_vx` — delay_timer = Vx
- [ ] `test_FX18_ld_st_vx` — sound_timer = Vx
- [ ] `test_FX1E_add_i_vx` — I += Vx
- [ ] `test_FX29_ld_f_vx` — I = FONT_START + Vx * 5
- [ ] `test_FX33_ld_b_vx` — BCD in memory[I..I+2]
- [ ] `test_FX55_ld_i_vx_modern` — V[0..x] to mem; I unchanged
- [ ] `test_FX65_ld_vx_i_modern` — mem to V[0..x]; I unchanged
- [ ] `test_invalid_opcode` — raises ValueError
- [ ] `test_stack_overflow` — raises RuntimeError

### T4: `test_timer.py` — 5 tests

- [ ] `test_no_decrement_below_16ms` — 15 ms elapsed → timers unchanged; returns corrected last_ms
- [ ] `test_single_decrement_at_17ms` — 17 ms → one decrement; return value = last_ms + 16.67
- [ ] `test_multiple_decrements_at_50ms` — 50 ms → 3 decrements; return value correct
- [ ] `test_timer_never_negative` — decrement to 0 stays 0
- [ ] `test_tick_returns_float` — return type is float, not None

### T5: `test_input.py` — 5 tests

- [ ] `test_keydown_maps_correctly` — K_1 → key_state[0x1] = True
- [ ] `test_keyup_releases` — K_1 up → key_state[0x1] = False
- [ ] `test_non_mapped_key_ignored` — K_T → no change
- [ ] `test_debounce_blocks_fast_repeat` — <100ms → second press ignored
- [ ] `test_debounce_allows_after_guard` — >100ms → press accepted

### T6: `test_audio.py` — 4 tests

- [ ] `test_beep_starts_when_st_positive` — sound_timer=1 → _playing=True
- [ ] `test_beep_stops_when_st_zero` — sound_timer=0 → _playing=False
- [ ] `test_beep_no_redundant_restart` — second update(1) does not re-init
- [ ] `test_beep_no_redundant_stop` — second update(0) does not error

### T7: `test_emulator.py` — 5 tests

- [ ] `test_init_loads_rom_and_font` — memory[0x200] has ROM data; memory[0x050] has font
- [ ] `test_init_zeroes_registers` — V, I, PC, SP, timers all 0/0x200; wait_key=False, wait_key_reg=0
- [ ] `test_pause_flag_toggles_running` — state.running flips
- [ ] `test_reset_reloads_rom` — memory cleared and re-populated
- [ ] `test_fx0a_wait_key_flag` — cpu sets wait_key=True, PC unchanged; emulator resolves on key press, PC+=2

### T8: Coverage gate

- [ ] `pytest --cache-clear` exits 0 (all tests pass)
- [ ] `python scripts/check_coverage.py` exits 0 (line≥90%, branch≥85%)
- [ ] `python scripts/ci_gate.py` exits 0

---

## Acceptance Criteria

- [ ] All 7 test files: at least 1 test per public function
- [ ] 35 opcode tests in test_cpu.py (one per instruction minimum)
- [ ] Tests use locally-constructed `EmulatorState`, no shared fixtures
- [ ] `conftest.py` provides `FONT` constant and `EmulatorState.new()` import
- [ ] `ruff check tests/` passes
- [ ] `mypy tests/` passes (may use `# type: ignore` for test-only hacks)
- [ ] `pytest --cache-clear` → all green
- [ ] Coverage: line≥90%, branch≥85%
