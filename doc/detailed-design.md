# Chip-8 Emulator — Detailed Design

## 1. Project File Structure

```
project_root/
├── doc/
│   ├── proposal.md
│   ├── high-level-design.md
│   ├── detailed-design.md          # this file
│   └── tasks/
├── src/
│   └── chip8/
│       ├── __init__.py             # empty
│       ├── contracts.py            # read-only constants (exists)
│       ├── emulator.py             # orchestrator, main loop
│       ├── cpu.py                  # 35 opcode handlers
│       ├── timer.py                # delay/sound timer
│       ├── display.py              # bool[64][32] bloom renderer
│       ├── input.py                # PC key → CHIP-8 hex mapping
│       ├── audio.py                # 1000 Hz square wave via pygame
│       └── rom.py                  # CLI + tkinter dialog loader
├── tests/
│   ├── test_cpu.py
│   ├── test_display.py
│   ├── test_timer.py
│   ├── test_input.py
│   ├── test_audio.py
│   ├── test_rom.py
│   └── test_emulator.py
├── scripts/
│   ├── ci_gate.py
│   └── check_coverage.py
├── rom/                            # 26 ROM images (not committed)
├── .gitignore
├── .gitattributes
├── .pre-commit-config.yaml
├── .python-version
├── pyproject.toml
├── README.md
└── uv.lock
```

## 2. Configuration Design

### 2.1 pyproject.toml (exists — reference only)

All tooling configuration is in `[tool.*]` sections.  The sole runtime
dependency list:

```toml
[project]
name = "chip8"
version = "0.1.0"
requires-python = ">=3.10,<3.11"
dependencies = [
    "pygame>=2.6.1",
]

[dependency-groups]
dev = [
    "pytest-cov>=6.0.0",
]
```

`numpy` is a transitive dependency of pygame; it must NOT be imported
in chip8 source code (per contracts.py RENDER_FORBIDDEN).

### 2.2 contracts.py (read-only — reference only)

Six sections: Hardware Specs, Display & Rendering, Timer & Frame Sync,
Input, Memory & Instruction Execution, Python Performance Bounds.
All constants are `typing.Final`.  Main code imports via
`from .contracts import ...`.

### 2.3 No Runtime Config Files

The emulator has zero external config files.  All tunable values live
in `contracts.py`.  Feature flags (debug overlay on/off, etc.) are
out of scope.  A `--rom <path>` CLI argument is the only runtime
parameter (handled by `rom.py`).

## 3. Data Structures

### 3.1 `EmulatorState` (defined in emulator.py)

```python
from dataclasses import dataclass, field

@dataclass
class EmulatorState:
    memory: bytearray                # 4096 bytes
    V: list[int]                     # [0] * 16
    I: int                           # address register
    PC: int                          # program counter
    SP: int                          # stack pointer
    stack: list[int]                 # [0] * 16
    delay_timer: int                 # 0-255
    sound_timer: int                 # 0-255
    display_buffer: list[list[bool]] # display_buffer[x][y]
    key_state: list[bool]            # [False] * 16
    rom_path: str                    # for reset
    running: bool                    # False = paused
    error_message: str               # "" = no error
    wait_key: bool                   # FX0A: True if waiting for key press
    wait_key_reg: int                # FX0A: target register V-reg index

    @staticmethod
    def new() -> "EmulatorState":
        return EmulatorState(
            memory=bytearray(4096),
            V=[0] * 16,
            I=0,
            PC=0x200,
            SP=0,
            stack=[0] * 16,
            delay_timer=0,
            sound_timer=0,
            display_buffer=[[False] * 32 for _ in range(64)],
            key_state=[False] * 16,
            rom_path="",
            running=True,
            error_message="",
            wait_key=False,
            wait_key_reg=0,
        )
```

### 3.2 Built-in Font (embedded in emulator.py init)

Standard 4×5 pixel font, 80 bytes, loaded into `memory[0x050..0x09F]`:

```python
FONT: bytearray = bytearray([
    0xF0, 0x90, 0x90, 0x90, 0xF0,  # 0
    0x20, 0x60, 0x20, 0x20, 0x70,  # 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0,  # 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0,  # 3
    0x90, 0x90, 0xF0, 0x10, 0x10,  # 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0,  # 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0,  # 6
    0xF0, 0x10, 0x20, 0x40, 0x40,  # 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0,  # 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0,  # 9
    0xF0, 0x90, 0xF0, 0x90, 0x90,  # A
    0xE0, 0x90, 0xE0, 0x90, 0xE0,  # B
    0xF0, 0x80, 0x80, 0x80, 0xF0,  # C
    0xE0, 0x90, 0x90, 0x90, 0xE0,  # D
    0xF0, 0x80, 0xF0, 0x80, 0xF0,  # E
    0xF0, 0x80, 0xF0, 0x80, 0x80,  # F
])
```

### 3.3 Key Mapping Table (input.py)

```python
KEY_MAP: dict[int, int] = {
    pygame.K_1: 0x1, pygame.K_2: 0x2, pygame.K_3: 0x3, pygame.K_4: 0xC,
    pygame.K_q: 0x4, pygame.K_w: 0x5, pygame.K_e: 0x6, pygame.K_r: 0xD,
    pygame.K_a: 0x7, pygame.K_s: 0x8, pygame.K_d: 0x9, pygame.K_f: 0xE,
    pygame.K_z: 0xA, pygame.K_x: 0x0, pygame.K_c: 0xB, pygame.K_v: 0xF,
}
```

## 4. Module Detailed Design

### 4.1 `rom.py`

```python
# Public API
def load_rom(arg_path: str | None = None) -> tuple[bytearray, str]:
    """Resolve ROM path and return (data, path)."""

def resolve_path(arg_path: str | None) -> str:
    """CLI --rom arg wins, else tkinter.filedialog fallback."""

def validate(data: bytes) -> None:
    """Raise ValueError if len(data) > MAX_ROM_SIZE."""
```

**Flow:**

```
resolve_path():
  if arg_path:
      return arg_path
  import tkinter.filedialog as fd
  root = tkinter.Tk()
  root.withdraw()
  path = fd.askopenfilename(
      filetypes=[("CHIP-8 ROM", "*.ch8"), ("All Files", "*.*")],
  )
  root.destroy()
  return path
```

`tkinter` is imported inside the function body — never at module top-level.

### 4.2 `emulator.py`

```python
# Public API
def init(rom_data: bytearray, rom_path: str) -> EmulatorState: ...
def run(state: EmulatorState) -> None: ...
```

**`run()` main loop (pseudocode):**

```python
def run(state: EmulatorState) -> None:
    pygame.init()
    screen = pygame.display.set_mode((640, 320))
    clock = pygame.time.Clock()
    last_timer_ms = time.perf_counter() * 1000

    while True:
        # 1. Event processing (always, even when paused)
        for event in pygame.event.get():
            match event.type:
                case pygame.QUIT:
                    return
                case pygame.KEYDOWN:
                    match event.key:
                        case pygame.K_ESCAPE:
                            state.running = not state.running
                            if state.error_message:
                                state.error_message = ""
                        case pygame.K_BACKSPACE:
                            reload_rom(state)
                            state.running = True
                        case _:
                            input.handle_keydown(event.key, state.key_state)
                case pygame.KEYUP:
                    input.handle_keyup(event.key, state.key_state)

        # 2. FX0A key-wait handling (before CPU execution)
        if state.wait_key:
            for i, pressed in enumerate(state.key_state):
                if pressed:
                    state.V[state.wait_key_reg] = i
                    state.PC += 2
                    state.wait_key = False
                    break

        # 3. Emulation (only when running, no error, and not waiting for key)
        elif state.running and not state.error_message:
            try:
                cpu.execute(state, INSTRUCTIONS_PER_FRAME)
            except (ValueError, RuntimeError, IndexError) as e:
                state.error_message = str(e)
                state.running = False

        # 4. Timer (always)
        now_ms = time.perf_counter() * 1000
        last_timer_ms = timer.tick(state, now_ms, last_timer_ms)

        # 5. Render
        display.render(screen, state.display_buffer, state.error_message)

        # 6. Audio
        audio.update(state.sound_timer)

        # 7. Frame pacing
        clock.tick(FRAME_SYNC_HZ)
```

### 4.3 `cpu.py`

```python
# Public API
def execute(state: EmulatorState, cycles: int) -> None:
    """Execute `cycles` instructions from state.PC.

    Modifies state in-place.
    """
```

**Instruction reference — 35 opcodes with masks and behavior:**

| # | Mnemonic | Opcode | Mask | Description |
|---|----------|--------|------|-------------|
| 1 | CLS | 00E0 | FFFF | Clear display (all False) |
| 2 | RET | 00EE | FFFF | PC = stack[--SP] |
| 3 | JP addr | 1NNN | F000 | PC = NNN |
| 4 | CALL addr | 2NNN | F000 | stack[SP++] = PC; PC = NNN |
| 5 | SE Vx, byte | 3XNN | F000 | if Vx == NN: PC += 2 |
| 6 | SNE Vx, byte | 4XNN | F000 | if Vx != NN: PC += 2 |
| 7 | SE Vx, Vy | 5XY0 | F00F | if Vx == Vy: PC += 2 |
| 8 | LD Vx, byte | 6XNN | F000 | Vx = NN |
| 9 | ADD Vx, byte | 7XNN | F000 | Vx = (Vx + NN) & 0xFF |
| 10 | LD Vx, Vy | 8XY0 | F00F | Vx = Vy |
| 11 | OR Vx, Vy | 8XY1 | F00F | Vx \|= Vy |
| 12 | AND Vx, Vy | 8XY2 | F00F | Vx &= Vy |
| 13 | XOR Vx, Vy | 8XY3 | F00F | Vx ^= Vy |
| 14 | ADD Vx, Vy | 8XY4 | F00F | Vx += Vy; VF = 1 if carry else 0 |
| 15 | SUB Vx, Vy | 8XY5 | F00F | VF = 1 if Vx > Vy; Vx -= Vy |
| 16 | SHR Vx | 8XY6 | F00F | VF = Vx & 1; Vx >>= 1 (modern) |
| 17 | SUBN Vx, Vy | 8XY7 | F00F | VF = 1 if Vy > Vx; Vx = Vy - Vx |
| 18 | SHL Vx | 8XYE | F00F | VF = (Vx >> 7) & 1; Vx <<= 1 (modern) |
| 19 | SNE Vx, Vy | 9XY0 | F00F | if Vx != Vy: PC += 2 |
| 20 | LD I, addr | ANNN | F000 | I = NNN |
| 21 | JP V0, addr | BNNN | F000 | PC = NNN + V[0] (modern) |
| 22 | RND Vx, byte | CXNN | F000 | Vx = random(0,255) & NN |
| 23 | DRW Vx, Vy, n | DXYN | F000 | Draw sprite (see §4.8) |
| 24 | SKP Vx | EX9E | F0FF | if key_state[Vx]: PC += 2 |
| 25 | SKNP Vx | EXA1 | F0FF | if not key_state[Vx]: PC += 2 |
| 26 | LD Vx, DT | FX07 | F0FF | Vx = delay_timer |
| 27 | LD Vx, K | FX0A | F0FF | Set wait flag; Vx ← key in emulator loop |
| 28 | LD DT, Vx | FX15 | F0FF | delay_timer = Vx |
| 29 | LD ST, Vx | FX18 | F0FF | sound_timer = Vx |
| 30 | ADD I, Vx | FX1E | F0FF | I += Vx |
| 31 | LD F, Vx | FX29 | F0FF | I = FONT_START + Vx * 5 |
| 32 | LD B, Vx | FX33 | F0FF | BCD(Vx) → memory[I..I+2] |
| 33 | LD [I], Vx | FX55 | F0FF | Dump V0..Vx to memory[I..I+x] |
| 34 | LD Vx, [I] | FX65 | F0FF | Load V0..Vx from memory[I..I+x] |

**Notes on modern quirks (per proposal §5):**
- `8XY6`/`8XYE`: shift Vx in place, ignore Vy operand.
- `FX55`/`FX65`: do NOT increment I after the operation.
- `BNNN`: use V0 as the offset register.

### 4.4 Sprite Drawing (opcode DXYN)

```
drw(Vx, Vy, n):
    VF = 0
    sprite_bytes = memory[I : I + n]
    for row in range(n):
        sprite_row = sprite_bytes[row]
        for col in range(8):
            if (sprite_row >> (7 - col)) & 1:
                pixel_x = (Vx + col) % 64
                pixel_y = (Vy + row) % 32
                if display_buffer[pixel_x][pixel_y]:
                    VF = 1
                display_buffer[pixel_x][pixel_y] ^= True
```

### 4.5 `timer.py`

```python
# Public API
def tick(state: EmulatorState, now_ms: float, last_ms: float) -> float:
    """Drift-resistant timer decrement.

    Accumulates elapsed ms and decrements once per
    (1000 / TIMER_DECREMENT_HZ) ≈ 16.67 ms.
    Returns corrected last_ms for caller to store.
    """
    elapsed = now_ms - last_ms
    ticks = max(0, int(elapsed // (1000.0 / TIMER_DECREMENT_HZ)))
    for _ in range(ticks):
        if state.delay_timer > 0:
            state.delay_timer -= 1
        if state.sound_timer > 0:
            state.sound_timer -= 1
    return last_ms + ticks * (1000.0 / TIMER_DECREMENT_HZ)
```

### 4.6 `display.py`

```python
# Public API
def render(screen: pygame.Surface, buf: list[list[bool]],
           error_msg: str) -> None:
    """Draw CHIP-8 display + optional error overlay."""
```

```python
def render(screen, buf, error_msg):
    for x in range(64):
        for y in range(32):
            color = COLOR_PALETTE_ON if buf[x][y] else COLOR_PALETTE_OFF
            pygame.draw.rect(screen, color, (x * 10, y * 10, 10, 10))

    if error_msg:
        # Render into separate surface, blit once (per §2.6 budget)
        font = pygame.font.SysFont("consolas", 16)
        text = font.render(f"ERROR: {error_msg}", True, (255, 0, 0), (0, 0, 0))
        screen.blit(text, (10, 10))

    pygame.display.flip()
```

### 4.7 `input.py`

```python
# Public API
def handle_keydown(pygame_key: int, key_state: list[bool]) -> None: ...
def handle_keyup(pygame_key: int, key_state: list[bool]) -> None: ...
```

**Debounce implementation:**

```python
_last_press_time: dict[int, float] = {}

def handle_keydown(pygame_key, key_state):
    chip8_key = KEY_MAP.get(pygame_key)
    if chip8_key is None:
        return
    now = time.perf_counter() * 1000
    last = _last_press_time.get(chip8_key, 0.0)
    if now - last >= KEY_REPEAT_GUARD_MS:
        key_state[chip8_key] = True
        _last_press_time[chip8_key] = now
```

### 4.8 `audio.py`

```python
# Public API
def update(sound_timer: int) -> None:
    """Play 1000 Hz square wave beep when ST > 0, stop when ST == 0."""
```

```python
import pygame.mixer

_SAMPLE_RATE = 44100
_FREQ = 1000
_sound: pygame.mixer.Sound | None = None
_playing = False

def _generate_beep() -> pygame.mixer.Sound:
    """Generate 1000 Hz square wave, period-aligned to prevent click.

    0.1s = 44100 * 0.1 = 4410 samples.  4410 / 44 = 100.227 — not integral.
    Truncate to 100 complete periods = 4400 samples.
    """
    import struct
    period = _SAMPLE_RATE // _FREQ          # 44
    half = period // 2                       # 22
    duration_cycles = int(_SAMPLE_RATE * 0.1) // period  # 100
    total_samples = duration_cycles * period             # 4400
    samples = []
    for i in range(total_samples):
        val = 32767 if (i % period) < half else -32768
        samples.append(struct.pack("<h", val))
    return pygame.mixer.Sound(buffer=b"".join(samples))

def update(sound_timer):
    global _sound, _playing
    if _sound is None:
        pygame.mixer.init(frequency=_SAMPLE_RATE, size=-16,
                          channels=1, buffer=AUDIO_BUFFER_FRAMES)
        _sound = _generate_beep()

    if sound_timer > 0 and not _playing:
        _sound.play(-1)   # loop indefinitely
        _playing = True
    elif sound_timer == 0 and _playing:
        _sound.stop()
        _playing = False
```

## 5. Hardware Timing Flow

```
Time (1 frame = 16.67 ms)
│
├─ Event poll (always)           ─┐
├─ Input dispatch (always)        ├─ < 1 ms combined
│                                  │
├─ [if running] CPU: 12 opcodes  ─┤ ~3-5 ms
│                                  │
├─ Timer: drift-compensated tick ─┤ < 0.1 ms
├─ Display: 2048 rects           ─┤ ~2-4 ms
├─ Audio: update mixer state     ─┤ < 0.1 ms
├─ pygame.display.flip()         ─┤ ~2-5 ms (vsync-dependent)
│                                  │
├─ clock.tick(60) → sleep remainder
│
Total budget: 16.67 ms. Worst case: ~15 ms.
```

**Speed note (Q3: A):** 12 opcodes/frame × 60 FPS = 720 IPS.
Deviation from 700 IPS ≈ +2.8%, acceptable for all 26 bundled ROMs.

The `clock.tick(60)` in emulator.py ensures frame pacing;
`timer.tick()` uses wall-clock ms to keep timer frequency exact
regardless of frame jitter.

## 6. Interface Conventions

### 6.1 Module Signatures

| Module | Exports | Pattern |
|--------|---------|---------|
| `rom.py` | `load_rom`, `resolve_path`, `validate` | function-based |
| `emulator.py` | `EmulatorState`, `init`, `run` | class + functions |
| `cpu.py` | `execute` | single entry function |
| `timer.py` | `tick` | stateless; mutates state arg |
| `display.py` | `render` | stateless; takes pygame Surface |
| `input.py` | `handle_keydown`, `handle_keyup` | module-level dict for debounce |
| `audio.py` | `update` | module-level Sound singleton |

### 6.2 Golden Rule

Every module function receives the data it mutates as an explicit
parameter.  No module reads global state (except `contracts.py`
constants).  This enables unit testing each module with a
locally-constructed `EmulatorState`.

### 6.3 contracts.py Access

All modules import contracts via:

```python
from .contracts import MEMORY_SIZE, PROGRAM_START, ...  # etc.
```

`contracts.py` is imported only, never mutated.  Tests needing variant
configs must copy the constants into `tests/conftest.py` or
`tests/contracts_test.py`.

## 7. Performance Design

### 7.1 Frame Budget Allocations

| Step | Budget |
|------|--------|
| Event handling | < 1 ms |
| CPU execute (12 instructions) | < 5 ms |
| Timer tick | < 0.1 ms |
| Display render (2048 rects) | < 4 ms |
| Audio update | < 0.1 ms |
| flip + clock.tick sleep | ~7 ms (auto) |

### 7.2 GC Suspension (Removed)

`GC_SUSPEND_DURING_RENDER` is now `False`.  The 2048 `draw.rect`
calls operate on pre-allocated Surfaces with zero heap allocation —
Python's cyclic GC never triggers during render.  Toggling
`gc.disable()`/`gc.enable()` per frame adds unnecessary mutex
overhead and micro-jitter.  Removed from contracts.py and
emulator.py.

### 7.3 No Allocations in Hot Path

- `display_buffer[x][y]` is bool mutation, not list append
- `key_state[i]` is bool flip
- Opcode dispatch uses `match/case` (no dict lookup)
- `pygame.draw.rect` reuses the same Surface pointer

## 8. Testing Strategy

### 8.1 Test Matrix

| Module | Test File | Key Assertions |
|--------|-----------|----------------|
| cpu | `test_cpu.py` | Each of 35 opcodes mutates state correctly |
| display | `test_display.py` | draw-rect counts, color correctness, buffer isolation |
| timer | `test_timer.py` | Drift accumulates, decrements at 16.67 ms boundaries |
| input | `test_input.py` | Key mapping correct, debounce blocks < 100 ms repeats |
| audio | `test_audio.py` | Sound plays when ST > 0, stops at 0 |
| rom | `test_rom.py` | Rejects oversized, accepts <= 3584 bytes |
| emulator | `test_emulator.py` | Init state, pause flag toggle, reset reloads ROM |

### 8.2 Test Isolation Principle

Each module test constructs its own `EmulatorState` locally.
No module test depends on another module's implementation.

```python
# test_cpu.py example
def test_jp_opcode():
    state = EmulatorState.new()
    state.memory[0x200] = 0x12
    state.memory[0x201] = 0x34
    cpu.execute(state, cycles=1)
    assert state.PC == 0x1234
```

### 8.3 CI Commands

```bash
pytest --cache-clear                                # run tests + cov
python scripts/check_coverage.py                    # line≥90% branch≥85%
ruff check src/chip8                                # lint
ruff format --check src/chip8                       # format
mypy src/chip8                                      # type check
python scripts/ci_gate.py                           # unified gate
```

## 9. Exception Handling

### 9.1 Error Table

| Source | Exception | Catch Location | Behavior |
|--------|-----------|----------------|----------|
| `rom.validate()` | `ValueError` | `main.py` before `init()` | Error dialog → exit |
| `resolve_path()` | `FileNotFoundError` | `main.py` | Error dialog → exit |
| `cpu.execute()` | `ValueError` (bad opcode) | `emulator.run()` try/except | Freeze + overlay error |
| `cpu.execute()` | `RuntimeError` (stack overflow) | `emulator.run()` try/except | Freeze + overlay error |
| `cpu.execute()` | `IndexError` (OOB access) | `emulator.run()` try/except | Freeze + overlay error |

### 9.2 Recovery from Error State

When `state.error_message` is set:
1. `state.running` → False (freeze emulation)
2. Display shows red error text on black background
3. `Esc` clears error and toggles running to True
4. `Backspace` resets the emulator (reloads ROM, clears error)
5. Event loop runs normally — window never hangs

## 10. Key Process Workflows

### 10.1 wmStart→Load→Play

```
1. python -m chip8 [--rom roms/PONG]
2. rom.resolve_path()        → file dialog or CLI
3. rom.validate(raw_bytes)   → ValueError if > 3584
4. emulator.init(rom_data)   → populate memory, font, zero all regs
5. emulator.run()
   ├── pygame.init()
   ├── display.render()      → green "boot screen" (display_buffer all False)
   └── main loop             → 60 FPS, 12 ops/frame
```

### 10.2 Pause→Resume

```
Esc KEYDOWN
  → state.running = not state.running
  → if state.error_message: state.error_message = ""
  → next frame: cpu.execute() skipped while running is False
  → display.render() still runs (static image shown)
  → audio.update(0)          → beep stops if timer still > 0

Esc KEYDOWN again
  → state.running = True
  → normal loop resumes
```

### 10.3 Reset

```
Backspace KEYDOWN
  → data = open(state.rom_path, "rb").read()
  → emulator.init(data, state.rom_path)
  → state.running = True
  → error_message cleared
```

### 10.4 Error→Recovery

```
cpu.execute() raises ValueError("Unknown opcode 0xFFFF")
  ↓
emulator.run() try/except catches
  ↓
state.error_message = "Unknown opcode 0xFFFF"
state.running = False
  ↓
display.render() draws error overlay text
  ↓
User presses Esc:
  state.error_message = ""
  state.running = True
  ↓
Or presses Backspace:
  reload ROM → full reset
```

## 11. Implementation Order

| Phase | Modules | Depends On | Deliverable |
|-------|---------|------------|-------------|
| 1 | `contracts.py` | nothing | exists |
| 2 | `rom.py` | contracts | ROM loads, validates |
| 3 | `display.py` | contracts | 640×320 green screen |
| 4 | `cpu.py` (draw-less) | contracts | decode + non-draw ops |
| 5 | `cpu.py` (DRW) | display | sprite drawing |
| 6 | `timer.py` | contracts | drift-compensated decrement |
| 7 | `input.py` | contracts | key mapping + debounce |
| 8 | `audio.py` | contracts | 1000 Hz beep |
| 9 | `emulator.py` | all above | integrated main loop |
| 10 | tests/ | all above | 90%/85% coverage |
