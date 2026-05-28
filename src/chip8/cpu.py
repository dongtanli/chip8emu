from __future__ import annotations

import random
from typing import TYPE_CHECKING

from .contracts import FONT_SET_BYTE_HEIGHT, FONT_START

if TYPE_CHECKING:
    from .emulator import EmulatorState


def _fetch(state: EmulatorState) -> int:
    pc = state.PC
    if pc < 0 or pc > 0xFFE:
        raise IndexError(f"PC out of bounds: {pc:#06X}")
    opcode = (state.memory[pc] << 8) | state.memory[pc + 1]
    state.PC += 2
    return opcode


def execute(state: EmulatorState, cycles: int) -> None:
    for _ in range(cycles):
        opcode = _fetch(state)
        x = (opcode >> 8) & 0xF
        y = (opcode >> 4) & 0xF
        n = opcode & 0xF
        nn = opcode & 0xFF
        nnn = opcode & 0x0FFF

        match opcode & 0xF000:
            case 0x0000:
                if opcode == 0x00E0:
                    for col in range(64):
                        for row in range(32):
                            state.display_buffer[col][row] = False
                elif opcode == 0x00EE:
                    if state.SP <= 0:
                        raise RuntimeError("Stack underflow")
                    state.SP -= 1
                    state.PC = state.stack[state.SP]
                else:
                    raise ValueError(f"Unknown opcode {opcode:#06X}")
            case 0x1000:
                state.PC = nnn
            case 0x2000:
                if state.SP >= 16:
                    raise RuntimeError("Stack overflow")
                state.stack[state.SP] = state.PC
                state.SP += 1
                state.PC = nnn
            case 0x3000:
                if state.V[x] == nn:
                    state.PC += 2
            case 0x4000:
                if state.V[x] != nn:
                    state.PC += 2
            case 0x5000:
                if state.V[x] == state.V[y]:
                    state.PC += 2
            case 0x6000:
                state.V[x] = nn
            case 0x7000:
                state.V[x] = (state.V[x] + nn) & 0xFF
            case 0x8000:
                match opcode & 0xF00F:
                    case 0x8000:
                        state.V[x] = state.V[y]
                    case 0x8001:
                        state.V[x] |= state.V[y]
                    case 0x8002:
                        state.V[x] &= state.V[y]
                    case 0x8003:
                        state.V[x] ^= state.V[y]
                    case 0x8004:
                        total = state.V[x] + state.V[y]
                        state.V[0xF] = 1 if total > 0xFF else 0
                        state.V[x] = total & 0xFF
                    case 0x8005:
                        state.V[0xF] = 1 if state.V[x] > state.V[y] else 0
                        state.V[x] = (state.V[x] - state.V[y]) & 0xFF
                    case 0x8006:
                        state.V[0xF] = state.V[x] & 1
                        state.V[x] >>= 1
                    case 0x8007:
                        state.V[0xF] = 1 if state.V[y] > state.V[x] else 0
                        state.V[x] = (state.V[y] - state.V[x]) & 0xFF
                    case 0x800E:
                        state.V[0xF] = (state.V[x] >> 7) & 1
                        state.V[x] = (state.V[x] << 1) & 0xFF
                    case _:
                        raise ValueError(f"Unknown opcode {opcode:#06X}")
            case 0x9000:
                if state.V[x] != state.V[y]:
                    state.PC += 2
            case 0xA000:
                state.I = nnn
            case 0xB000:
                state.PC = nnn + state.V[0]
            case 0xC000:
                state.V[x] = random.randint(0, 255) & nn
            case 0xD000:
                state.V[0xF] = 0
                vx = state.V[x]
                vy = state.V[y]
                for row in range(n):
                    sprite_byte = state.memory[state.I + row]
                    for col in range(8):
                        if (sprite_byte >> (7 - col)) & 1:
                            pixel_x = (vx + col) % 64
                            pixel_y = (vy + row) % 32
                            if state.display_buffer[pixel_x][pixel_y]:
                                state.V[0xF] = 1
                            state.display_buffer[pixel_x][pixel_y] ^= True
            case 0xE000:
                if (opcode & 0xFF) == 0x9E:
                    if state.key_state[state.V[x]]:
                        state.PC += 2
                elif (opcode & 0xFF) == 0xA1:
                    if not state.key_state[state.V[x]]:
                        state.PC += 2
                else:
                    raise ValueError(f"Unknown opcode {opcode:#06X}")
            case 0xF000:
                match opcode & 0xF0FF:
                    case 0xF007:
                        state.V[x] = state.delay_timer
                    case 0xF00A:
                        state.wait_key = True
                        state.wait_key_reg = x
                        state.PC -= 2
                    case 0xF015:
                        state.delay_timer = state.V[x]
                    case 0xF018:
                        state.sound_timer = state.V[x]
                    case 0xF01E:
                        state.I += state.V[x]
                    case 0xF029:
                        state.I = FONT_START + state.V[x] * FONT_SET_BYTE_HEIGHT
                    case 0xF033:
                        value = state.V[x]
                        state.memory[state.I] = value // 100
                        state.memory[state.I + 1] = (value // 10) % 10
                        state.memory[state.I + 2] = value % 10
                    case 0xF055:
                        for i in range(x + 1):
                            state.memory[state.I + i] = state.V[i]
                    case 0xF065:
                        for i in range(x + 1):
                            state.V[i] = state.memory[state.I + i]
                    case _:
                        raise ValueError(f"Unknown opcode {opcode:#06X}")
            case _:
                raise ValueError(f"Unknown opcode {opcode:#06X}")

        if state.PC < 0 or state.PC > 0xFFE:
            raise IndexError(f"PC out of bounds after instruction: {state.PC:#06X}")
