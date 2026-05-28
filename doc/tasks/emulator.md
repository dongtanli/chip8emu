# emulator.py — Task List

## Module Overview

Top-level orchestrator. Owns `EmulatorState` dataclass. Coordinates
the main loop: event dispatch → FX0A key-wait → CPU execution →
timer tick → render → audio. Handles pause/resume (Esc) and reset
(Backspace). Wraps `cpu.execute()` in try/except for crash protection.

**Public API (per detailed-design §4.2):**

```python
def init(rom_data: bytearray, rom_path: str) -> EmulatorState: ...
def run(state: EmulatorState) -> None: ...
```

**Depends On:** all other modules (cpu, display, timer, input, audio,
contracts)

---

## Task Checklist

### T1: `EmulatorState` dataclass

- [ ] All 14 fields per detailed-design §3.1 (incl. wait_key, wait_key_reg)
- [ ] `EmulatorState.new()` static factory method — returns zeroed state
- [ ] `display_buffer` is column-major: `display_buffer[x][y]`

### T2: `init()` — state initialization

- [ ] Copy ROM into `memory[PROGRAM_START : PROGRAM_START + len(rom_data)]`
- [ ] Copy `FONT` (80 bytes) into `memory[FONT_START : FONT_START + 80]`
- [ ] `V` = [0]*16, `I` = 0, `PC` = PROGRAM_START, `SP` = 0
- [ ] `stack` = [0]*16, timers = 0
- [ ] `display_buffer` = all False, `key_state` = all False
- [ ] `rom_path` stored for reset, `running` = True, `error_message` = ""
- [ ] `wait_key` = False, `wait_key_reg` = 0

### T3: `run()` — main loop structure

- [ ] `pygame.init()`
- [ ] `screen = pygame.display.set_mode((640, 320))`
- [ ] `clock = pygame.time.Clock()`
- [ ] `last_timer_ms = time.perf_counter() * 1000`
- [ ] Infinite while loop → 7-step frame per detailed-design §4.2

### T4: Event processing (step 1, always)

- [ ] `pygame.QUIT` → return (clean exit)
- [ ] `pygame.KEYDOWN`:
  - [ ] `Esc` → toggle `state.running`; clear `error_message` if set
  - [ ] `Backspace` → `reset_emulator(state)`
  - [ ] Others → `input.handle_keydown(event.key, state.key_state)`
- [ ] `pygame.KEYUP` → `input.handle_keyup(event.key, state.key_state)`

### T5: FX0A key-wait handling (step 2, before CPU)

- [ ] If `state.wait_key` is True:
  - [ ] Iterate `state.key_state`; find first pressed key
  - [ ] Store key index into `state.V[state.wait_key_reg]`
  - [ ] `state.PC += 2` (advance past the FX0A instruction)
  - [ ] `state.wait_key = False`
- [ ] If no key pressed, skip CPU execution this frame (PC frozen)

### T6: CPU execution (step 3, only when not waiting + running + no error)

- [ ] Wrap in `try/except (ValueError, RuntimeError, IndexError)`:
  - [ ] `cpu.execute(state, INSTRUCTIONS_PER_FRAME)`
- [ ] On exception: `state.error_message = str(e)`, `state.running = False`
- [ ] Use `elif` after FX0A check so CPU is skipped while waiting

### T7: Timer tick (step 4, always)

- [ ] `now_ms = time.perf_counter() * 1000`
- [ ] `last_timer_ms = timer.tick(state, now_ms, last_timer_ms)`
- [ ] `tick()` returns corrected `last_ms` (float); caller stores it

### T8: Render (step 5, always)

- [ ] `display.render(screen, state.display_buffer, state.error_message)`

### T9: Audio (step 6, always)

- [ ] `audio.update(state.sound_timer)`

### T10: Frame pacing (step 7)

- [ ] `clock.tick(FRAME_SYNC_HZ)` → enforces 60 FPS cap

### T11: GC suspension (REMOVED)

- [ ] GC_SUSPEND_DURING_RENDER is False — render path is zero-allocation; no gc toggle needed

### T12: `reset_emulator()` helper

- [ ] Re-read ROM from `state.rom_path`
- [ ] Call `init()` with fresh data → new state
- [ ] Preserve `rom_path`, set `running = True`, clear `error_message`

---

## Acceptance Criteria

- [ ] `init()` produces valid zeroed state with ROM and font loaded
- [ ] `run()` starts a 640×320 window that responds to events
- [ ] Press `Esc` → emulation freezes (display freeze-frames)
- [ ] Press `Esc` again → emulation resumes
- [ ] Press `Backspace` → ROM reloads, emulation restarts
- [ ] CPU error (bad opcode) → emulation freezes + red error text visible
- [ ] `Esc` after error → error cleared, emulation resumes
- [ ] FX0A wait → PC frozen until key pressed, then V[X] = key, PC += 2
- [ ] Window close (`QUIT`) → clean exit (no traceback)
- [ ] ruff check + format pass
- [ ] mypy strict pass
