# contracts.py -- AI read-only, do not modify
from enum import IntEnum, IntFlag
from typing import Final, Literal

# === Architectural Rules (enforced by review, not by code) ===
# R1: All Final constants in this file are READ-ONLY at runtime.
#     Tests needing variant configs MUST derive a copy in contracts_test.py.
#     Main code MUST import from this file only, never mutate.
# R2: Any new feature (save-state, fast-forward, palette-switch, etc.)
#     MUST bypass the core render/timer pipeline. Implement via post-process
#     hooks or debug-overlay layer. Never modify core execution flow.

# === Hardware Specs ===
MEMORY_SIZE: Final = 4096
PROGRAM_START: Final = 0x200
FONT_START: Final = 0x050
DISPLAY_WIDTH: Final = 64
DISPLAY_HEIGHT: Final = 32
REGISTER_COUNT: Final = 16
STACK_SIZE: Final = 16
TIMER_FREQ: Final = 60
CLOCK_SPEED: Final = 700

# === 1. Display & Rendering ===
PIXEL_SCALE_FACTOR: Final = 10
COLOR_PALETTE_ON: Final = (0, 255, 0)
COLOR_PALETTE_OFF: Final = (0, 0, 0)
DRAW_RULE: Final = "XOR_WRAP_COLLISION"
# RENDER METHOD: bool[64][32] buffer, pygame.draw.rect per pixel, x*10 y*10 scale.
# FORBIDDEN: Surface.set_at, pygame.transform.scale, numpy vectorization.
RENDER_METHOD: Final = "BOOL_BUFFER_DRAW_RECT"
RENDER_FORBIDDEN: Final = ("SURFACE_SET_AT", "TRANSFORM_SCALE", "NUMPY_VECTORIZE")

# === 2. Timer & Frame Sync ===
TIMER_DECREMENT_HZ: Final = 60
FRAME_SYNC_HZ: Final = 60
INSTRUCTIONS_PER_FRAME: Final = 12  # opcodes executed per frame, NOT hardware clock cycles
SOUND_ACTIVE_WHEN: Final = "SOUND_TIMER > 0"

# === 3. Input ===
KEYPAD_SIZE: Final = 16
INPUT_POLL_MODE: Final = "NON_BLOCKING_EVENT"
KEY_REPEAT_GUARD_MS: Final = 100

# === 4. Memory & Instruction Execution ===
FONT_SET_BYTE_HEIGHT: Final = 5
FONT_SET_COUNT: Final = 16
MAX_ROM_SIZE: Final = MEMORY_SIZE - PROGRAM_START
INSTRUCTION_ENDIAN: Final = "BIG"
VF_COLLISION_RULE: Final = "SET_ON_PIXEL_OFF"

# === 5. Python Performance Bounds ===
FRAME_TIME_BUDGET_MS: Final = 16.67
GC_SUSPEND_DURING_RENDER: Final = False  # 2048 draw.rect = zero allocation; gc toggle causes jitter
AUDIO_SAMPLE_RATE: Final = 44100
AUDIO_BUFFER_FRAMES: Final = 2


# === Instruction Set (35 total, no extension allowed) ===
class Opcode(IntEnum):
    CLS = 0x00E0
    RET = 0x00EE
    JP = 0x1000
    CALL = 0x2000
    SE_VX_BYTE = 0x3000
    SNE_VX_BYTE = 0x4000
    SE_VX_VY = 0x5000
    LD_VX_BYTE = 0x6000
    ADD_VX_BYTE = 0x7000
    # ... 35 total (full list in detailed-design.md)


# === Instruction Decode Formats ===
class InstructionFormat(IntFlag):
    ZERO_PAGE = 0x0000
    JUMP_CALL = 0x1000
    IMMEDIATE = 0x3000
    REGISTER_OP = 0x5000
    MEMORY_OP = 0xA000
    # ... additional formats ...


# === Type Aliases ===
Address = int
Register = int
Byte = int
Word = int


# === Runtime Validation ===
def validate_address(addr: Address) -> Literal[True]:
    assert 0 <= addr < 0x1000, f"Invalid address: {hex(addr)}"
    return True
