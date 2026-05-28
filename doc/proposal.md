# Chip-8 Emulator — Proposal

## 1. Project Overview

Develop a CHIP-8 interpreter/emulator in Python 3.10. The emulator loads CHIP-8 ROM images, executes the original 35-instruction set, renders 64x32 pixel display at 10x scale (640x320 window), produces beep sound via pygame mixer, and accepts input through a classic PC keyboard mapping. A built-in control overlay provides pause/reset operations.

## 2. Tech Stack (Locked)

| Component | Choice |
|-----------|--------|
| Language | Python 3.10.20 |
| Project Manager | uv |
| Rendering/Audio/Input | pygame 2.6.1 |
| Lint/Format | ruff |
| Type Check | mypy (strict) |
| Test | pytest + pytest-cov |
| Coverage Gate | line >= 90%, branch >= 85% |

## 3. Hardware Specification (from contracts.py)

| Spec | Value |
|------|-------|
| Memory | 4096 bytes |
| Program start | 0x200 |
| Font start | 0x050 |
| Display | 64 x 32 pixels |
| Registers | V0-VF (16) |
| Stack depth | 16 |
| Timer frequency | 60 Hz |
| Default clock | 700 instructions/sec |

## 4. Functional Requirements

### 4.1 Core Loop
- Fetch 16-bit opcode from memory at PC
- Decode and execute one of 35 instructions
- Decrement delay timer and sound timer at 60 Hz (independent of CPU clock)
- Render display at 60 FPS, ~12 instructions per frame
- Sound: play square-wave beep when ST > 0, silent when ST == 0

### 4.2 ROM Loading
- Priority 1: `--rom <path>` CLI argument (e.g. `python -m chip8 --rom roms/TETRIS`)
- Priority 2: if no CLI arg, open `tkinter.filedialog.askopenfilename()` on startup
- tkinter imported only once at load time; never touches the game loop
- Filter: `*.ch8` and all files (ROMs often have no extension)
- Validate ROM size <= 3584 bytes (MAX_ROM_SIZE)
- Reject oversized files with an error dialog

### 4.3 Display
- 640 x 320 window (64 x 32 scaled 10x)
- Color: green (#00FF00) on black (#000000)
- Buffer: `bool[64][32]` array (not numpy, pure Python list-of-lists)
- Rendering: `for y in range(32): for x in range(64):` → `pygame.draw.rect(surface, color, (x*10, y*10, 10, 10))`
- FORBIDDEN: `Surface.set_at`, `pygame.transform.scale`, numpy vectorization (per contracts.py)
- No framebuffer abstraction — write directly to pygame surface

### 4.4 Sound
- pygame.mixer with 44100 Hz sample rate, 2 buffer frames
- Generate square wave tone while sound timer > 0

### 4.5 Input
- Classic CHIP-8 key mapping:

```
PC Key  →  CHIP-8 Key
  1 2 3 4  →  1 2 3 C
  Q W E R  →  4 5 6 D
  A S D F  →  7 8 9 E
  Z X C V  →  A 0 B F
```

- Non-blocking event polling via pygame event queue
- 100 ms key repeat guard to prevent input overflow

### 4.6 Control Panel (Debug Overlay)
- **Pause/Resume**: `Esc` key — freeze emulation loop, resume on second press
- **Reset ROM**: `Backspace` key — reload currently loaded ROM from its file path
- Implemented as post-process layer per contracts.py R2
- No speed/fast-forward control

## 5. Instruction Behavior (Quirks)

Adopt **modern CHIP-48/Super style** behavior for the following controversial instructions:

| Instruction | Behavior |
|-------------|----------|
| 8XY6 / 8XYE (Shift) | Shift VX in place (ignore VY) |
| FX55 / FX65 (Load/Store) | Do NOT increment I register |
| BNNN (Jump with offset) | BNNN = jump to NNN + VX (use V0 in modern mode) |

## 6. ROM Test Suite

Project ships with 26 ROMs in `rom/`:

- **Root**: BRIX (280B), PONG (246B), TETRIS (494B)
- **c8games/**: 15PUZZLE, BLINKY, BLITZ, BRIX, CONNECT4, GUESS, HIDDEN, INVADERS, KALEID, MAZE, MERLIN, MISSILE, PONG, PONG2, PUZZLE, SYZYGY, TANK, TETRIS, TICTAC, UFO, VBRIX, VERS, WIPEOFF

## 7. Non-Goals (Explicitly Out of Scope)

- SuperChip / Chip-8E / XO-CHIP instruction extensions
- Custom color palettes or screen scaling factors
- Save-state / load-state
- Speed control (fixed 700 IPS)
- Debugger or disassembler
- tkinter beyond one-time file dialog (no menus, no secondary windows)

## 8. Module Breakdown (Initial)

| Module | Responsibility |
|--------|---------------|
| `cpu.py` | Fetch-decode-execute loop, 35 opcode handlers |
| `display.py` | 64x32 buffer + 10x scale rendering via for-loop |
| `timer.py` | 60 Hz delay/sound timer decrement |
| `input.py` | Keyboard mapping, event polling, key repeat guard |
| `audio.py` | Square wave generation, pygame mixer bridge |
| `rom.py` | ROM file loading, validation, file-open dialog |
| `emulator.py` | Top-level orchestrator, main loop, pause/reset |
| `contracts.py` | Read-only constants (already exists) |

## 9. Acceptance Criteria

- [ ] Load and play PONG with visible display and responsive input
- [ ] Load and play TETRIS with correct rendering
- [ ] Sound beeps when sound timer is active
- [ ] Pause key freezes and resumes emulation
- [ ] Reset key reloads ROM to initial state
- [ ] Oversized ROM files rejected with error
- [ ] pytest coverage: line >= 90%, branch >= 85% (verified by `scripts/check_coverage.py`, not `--cov-fail-under`)
- [ ] ruff check + format + mypy pass with zero errors
- [ ] CI gate (`python scripts/ci_gate.py`) exits 0
