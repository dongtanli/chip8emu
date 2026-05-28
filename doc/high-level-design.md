# Chip-8 Emulator — High-Level Design

## 1. Architecture Overview

```
                        main.py (entry point)
                              |
                    +---------v---------+
                    |    emulator.py    |  (orchestrator)
                    |  owns all state   |
                    +--+---+---+---+---++
                       |   |   |   |   |
          +------------+   |   |   |   +------------+
          |                |   |   |                |
    +-----v-----+  +-------v---v-------+  +---------v--------+
    |  rom.py   |  |     cpu.py        |  |   pygame event   |
    | load/     |  | fetch-decode-exec |  |     loop         |
    | validate  |  | 35 opcodes        |  |   (in emulator)  |
    +-----------+  +-+---+---+---+---+-+  +---------+--------+
                     |   |   |   |   |              |
          +----------+   |   |   |   +-------+      |
          |              |   |   |           |      |
    +-----v-----+  +----v---v-+  |    +------v------v---+
    |  timer.py |  |display.py|  |    |    input.py     |
    | 60Hz      |  |64x32 buf |  |    | key mapping     |
    | delay/snd |  |10x scale |  |    | event poll      |
    +-----------+  +----------+  |    +-----------------+
                                 |
                          +------v------+
                          |  audio.py   |
                          | square wave |
                          | pygame mix  |
                          +-------------+
```

## 2. Module List & Responsibilities

### 2.1 `contracts.py` — Read-Only Constants

| Role | |
|------|---|
| Type | Static reference |
| Content | All `Final` constants: hardware specs, display, timer, input, memory, performance bounds |
| Rules | Imported by all modules; never mutated at runtime; tests derive copies in `contracts_test.py` |

### 2.2 `rom.py` — ROM Loader

| Role | |
|------|---|
| Input | CLI `--rom <path>` or `tkinter.filedialog` (fallback) |
| Output | `bytearray` of ROM content + file path string |
| Validation | Size <= `MAX_ROM_SIZE` (3584 bytes); reject oversized |

### 2.3 `emulator.py` — Orchestrator

| Role | |
|------|---|
| Owns | All emulator state (memory, registers, timers, display buffer, key state) |
| Lifecycle | `init(rom_data)` → `run()` → main loop → `quit()` |
| Main loop | 60 FPS, ~12 instructions/frame, timer decrement, render, audio |
| Control | `Esc` = pause/resume, `Backspace` = reset (reload ROM) |

### 2.4 `cpu.py` — CPU / Instruction Executor

| Role | |
|------|---|
| Input | Emulator state dict (memory, V[0..F], I, PC, SP, stack, display_buffer, key_state) |
| Output | Mutates state in place |
| Loop | Fetch 16-bit opcode → decode → execute → advance PC |
| Opcodes | 35 instructions, CHIP-48/Super style quirks |
| Draw | XOR + wrap collision; `VF = 1` when pixel turns 1→0 |

### 2.5 `timer.py` — Timer Subsystem

| Role | |
|------|---|
| Input | `delay_timer`, `sound_timer` (integers from emulator state) |
| Output | Decremented timer values |
| Frequency | 60 Hz (independent of CPU clock) |
| Rule | `sound_timer` trumps `delay_timer`: ensure both tick per frame |

### 2.6 `display.py` — Display Renderer

| Role | |
|------|---|
| Input | `display_buffer`: `bool[64][32]` (list of lists) |
| Output | `pygame.Surface` (640×320) |
| Method | `for y in range(32): for x in range(64): pygame.draw.rect(...)` |
| FORBIDDEN | `Surface.set_at`, `pygame.transform.scale`, numpy |

#### Rendering Performance Budget

2048 draw-rect calls per frame × 60 FPS = ~122,880 rects/sec.  Pygame
software rendering upper bound ≈ 10^6 rects/sec.  Current usage is
~12% of budget — no immediate risk, but no additional draw calls may be
added.  Any new visual feature (e.g. status overlay text) must render
into a **separate surface** and blit once, never increase per-pixel
draw calls.

### 2.7 `input.py` — Keyboard Input

| Role | |
|------|---|
| Input | `pygame.event.get()` raw events |
| Output | `key_state`: `bool[16]` mapping PC keys to CHIP-8 hex keys |
| Mapping | 1→1, 2→2, 3→3, 4→C; Q→4, W→5, E→6, R→D; A→7, S→8, D→9, F→E; Z→A, X→0, C→B, V→F |
| Guard | 100 ms minimum interval per key (debounce) |

### 2.8 `audio.py` — Sound Generator

| Role | |
|------|---|
| Input | `sound_timer` value |
| Output | Square wave beep via `pygame.mixer.Sound` |
| Logic | `ST > 0` → generate tone / resume; `ST == 0` → stop |
| Config | 44100 Hz, 2 buffer frames |

## 3. Module Dependencies

```
emulator.py  →  rom.py          (load ROM)
             →  cpu.py          (execute instructions)
             →  timer.py        (tick timers)
             →  display.py      (render frame)
             →  input.py        (poll keys)
             →  audio.py        (play/stop sound)
             →  contracts.py    (constants)

cpu.py       →  contracts.py    (constants, opcode enums)

timer.py     →  contracts.py    (TIMER_DECREMENT_HZ)

display.py   →  contracts.py    (PIXEL_SCALE_FACTOR, colors, RENDER_METHOD)

input.py     →  contracts.py    (KEYPAD_SIZE, KEY_REPEAT_GUARD_MS)

audio.py     →  contracts.py    (AUDIO_SAMPLE_RATE, AUDIO_BUFFER_FRAMES)

rom.py       →  contracts.py    (MAX_ROM_SIZE, PROGRAM_START)
```

No circular dependencies. `emulator.py` is the sole orchestrator; all other modules are leaf nodes.

## 4. Data Flow

### 4.1 Startup Flow

```
main.py
  → parse --rom from sys.argv
  → if no --rom: rom.py.open_dialog()  [tkinter, one-time]
  → rom.py.validate(bytes)             [size <= 3584]
  → emulator.init(rom_data)
       ├── memory[0x200..] = rom_data
       ├── memory[0x050..0x09F] = built-in font
       ├── V[0..F] = 0, I = 0
       ├── PC = 0x200, SP = 0
       ├── timers = 0
       ├── display_buffer = all False
   ├── key_state = all False
   ├── wait_key = False
   └── wait_key_reg = 0
  → emulator.run()
```

### 4.2 Frame Loop (60 FPS)

```
one_frame():
    1. input.poll()          → update key_state[16]
    2a.if wait_key           → check key_state; if pressed, store V[X]=key, PC+=2, clear wait_key
    2b.cpu.execute(12)       → modify memory/V/I/PC/SP/display_buffer/timers  (skipped if wait_key)
    3. timer.tick(now_ms)    → return corrected last_ms; decrement delay_timer, sound_timer
    4. display.render(buf)   → draw pygame.Surface from display_buffer
    5. audio.update(st)      → play/stop square wave based on sound_timer
    6. pygame.display.flip()
    7. frame_limiter(16.67ms)
```

#### Timer Drift Prevention

Per-frame `timer -= 1` is vulnerable to FPS fluctuation (e.g. 30 FPS
halves game speed).  Mitigation: `timer.tick()` uses
`time.perf_counter()` to accumulate elapsed milliseconds, decrementing
the timers once per `1000 / TIMER_DECREMENT_HZ` (~16.67 ms) slice.

```
timer.tick():
    elapsed = now_ms - last_tick_ms
    ticks = elapsed // 16.67
    for _ in range(ticks):
        if delay_timer > 0: delay_timer -= 1
        if sound_timer > 0: sound_timer -= 1
    return last_tick_ms + ticks * 16.67
```

### 4.3 Pause/Reset Flow

```
Esc (pause/resume):
    toggle running flag → main loop skips cpu.execute() when paused

Backspace (reset):
    reload ROM from stored file path → reinit emulator state → resume
```

## 5. Shared State Schema

Defined in `emulator.py`, passed to sub-modules as a typed dict or dataclass:

| Field | Type | Initial |
|-------|------|---------|
| `memory` | `bytearray` | 4096 zeros |
| `V` | `list[int]` | [0] * 16 |
| `I` | `int` | 0 |
| `PC` | `int` | 0x200 |
| `SP` | `int` | 0 |
| `stack` | `list[int]` | [0] * 16 |
| `delay_timer` | `int` | 0 |
| `sound_timer` | `int` | 0 |
| `display_buffer` | `list[list[bool]]` | [[False]*32 for _ in range(64)] |
| `key_state` | `list[bool]` | [False] * 16 |
| `wait_key` | `bool` | False |
| `wait_key_reg` | `int` | 0 |

Note: `display_buffer` is `display_buffer[x][y]` (column-major to match `x,y` draw coordinates).
`wait_key`/`wait_key_reg` implement FX0A non-blocking key-wait state machine.

## 6. Opcode Execution Flow (cpu.py)

```
fetch():
    opcode = memory[PC] << 8 | memory[PC+1]  (big-endian)
    PC += 2

decode_and_execute(opcode):
    match opcode & 0xF000:
        case 0x0000:
            match opcode:
                case 0x00E0 → cls()           clear display
                case 0x00EE → ret()           return from subroutine
        case 0x1000 → jp(opcode)              jump to NNN
        case 0x2000 → call(opcode)            call subroutine at NNN
        case 0x3000 → se_vx_byte(opcode)      skip if Vx == byte
        case 0x4000 → sne_vx_byte(opcode)     skip if Vx != byte
        case 0x5000 → se_vx_vy(opcode)        skip if Vx == Vy
        case 0x6000 → ld_vx_byte(opcode)      Vx = byte
        case 0x7000 → add_vx_byte(opcode)     Vx += byte
        case 0x8000: match opcode & 0x000F:
            case 0x0 → ld_vx_vy(...)
            case 0x1 → or_vx_vy(...)
            case 0x2 → and_vx_vy(...)
            case 0x3 → xor_vx_vy(...)
            case 0x4 → add_vx_vy(...)
            case 0x5 → sub_vx_vy(...)
            case 0x6 → shr_vx(...)            shift Vx in place (modern)
            case 0x7 → subn_vx_vy(...)
            case 0xE → shl_vx(...)            shift Vx in place (modern)
        case 0x9000 → sne_vx_vy(opcode)
        case 0xA000 → ld_i(opcode)            I = NNN
        case 0xB000 → jp_v0(opcode)           jump to NNN + V0 (modern)
        case 0xC000 → rnd_vx(opcode)          Vx = random & byte
        case 0xD000 → drw_vx_vy(opcode)       draw sprite
        case 0xE000: match opcode & 0x00FF:
            case 0x9E → skp_vx(...)
            case 0xA1 → sknp_vx(...)
        case 0xF000: match opcode & 0x00FF:
            case 0x07 → ld_vx_dt(...)
            case 0x0A → ld_vx_k(...)          set wait_key flag (non-blocking)
            case 0x15 → ld_dt_vx(...)
            case 0x18 → ld_st_vx(...)
            case 0x1E → add_i_vx(...)
            case 0x29 → ld_f_vx(...)
            case 0x33 → ld_b_vx(...)
            case 0x55 → ld_i_vx(...)         dump V0-Vx to memory
            case 0x65 → ld_vx_i(...)         load V0-Vx from memory
```

## 7. Error Handling Strategy

| Scenario | Handling |
|----------|----------|
| ROM > 3584 bytes | Reject with error dialog, do not start emulator |
| ROM file not found | Error dialog, exit |
| Invalid opcode | Raise `ValueError`; emulator catches, shows overlay message |
| Stack overflow (SP >= 16) | Raise `RuntimeError`; shows overlay message |

### 7.1 Runtime Crash Protection

The entire `cpu.execute()` call inside the main loop must be wrapped in
`try/except`.  An uncaught exception in `cpu.py` must **not** crash the
pygame main loop — there is no outer process supervisor.

```
# Inside emulator run loop:
try:
    cpu.execute(state, cycles=12)
except (ValueError, RuntimeError, IndexError) as e:
    state.running = False
    display.show_error_overlay(str(e))
```

Additionally, `pygame.event.get()` must always be processed (even while
paused or after error) so the window remains responsive.  The try-block
covers `cpu.execute()` only; rendering, audio, and timer tick are safe
to continue so the overlay remains visible.

## 8. pygame Event Processing Hierarchy

Events processed in-order per frame within `emulator.py`:

```
for event in pygame.event.get():
    1. QUIT          → exit emulator
    2. KEYDOWN:
       a. Esc        → toggle pause
       b. Backspace  → reset emulator
       c. 1-4/Q-R/A-F/Z-V → input.handle_keydown(event.key)
    3. KEYUP:
       1-4/Q-R/A-F/Z-V → input.handle_keyup(event.key)
```

Control keys (`Esc`, `Backspace`, `QUIT`) are handled directly in `emulator.py`. Game keys are delegated to `input.py`.
