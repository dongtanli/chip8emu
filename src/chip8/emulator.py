import time
from dataclasses import dataclass, field

import pygame

from chip8 import audio, cpu, display
from chip8 import input as input_mod
from chip8 import timer
from chip8.contracts import (
    FONT_SET_BYTE_HEIGHT,
    FONT_START,
    FRAME_SYNC_HZ,
    INSTRUCTIONS_PER_FRAME,
    MEMORY_SIZE,
    PROGRAM_START,
)

FONT: bytes = bytes([
    0xF0, 0x90, 0x90, 0x90, 0xF0,
    0x20, 0x60, 0x20, 0x20, 0x70,
    0xF0, 0x10, 0xF0, 0x80, 0xF0,
    0xF0, 0x10, 0xF0, 0x10, 0xF0,
    0x90, 0x90, 0xF0, 0x10, 0x10,
    0xF0, 0x80, 0xF0, 0x10, 0xF0,
    0xF0, 0x80, 0xF0, 0x90, 0xF0,
    0xF0, 0x10, 0x20, 0x40, 0x40,
    0xF0, 0x90, 0xF0, 0x90, 0xF0,
    0xF0, 0x90, 0xF0, 0x10, 0xF0,
    0xF0, 0x90, 0xF0, 0x90, 0x90,
    0xE0, 0x90, 0xE0, 0x90, 0xE0,
    0xF0, 0x80, 0x80, 0x80, 0xF0,
    0xE0, 0x90, 0x90, 0x90, 0xE0,
    0xF0, 0x80, 0xF0, 0x80, 0xF0,
    0xF0, 0x80, 0xF0, 0x80, 0x80,
])


@dataclass
class EmulatorState:
    memory: bytearray = field(default_factory=lambda: bytearray(MEMORY_SIZE))
    V: list[int] = field(default_factory=lambda: [0] * 16)
    I: int = 0  # noqa: E741
    PC: int = PROGRAM_START
    SP: int = 0
    stack: list[int] = field(default_factory=lambda: [0] * 16)
    delay_timer: int = 0
    sound_timer: int = 0
    display_buffer: list[list[bool]] = field(
        default_factory=lambda: [[False] * 32 for _ in range(64)]
    )
    key_state: list[bool] = field(default_factory=lambda: [False] * 16)
    rom_path: str = ""
    running: bool = True
    error_message: str = ""
    wait_key: bool = False
    wait_key_reg: int = 0

    @staticmethod
    def new() -> "EmulatorState":
        return EmulatorState()


def init(rom_data: bytearray, rom_path: str) -> EmulatorState:
    state = EmulatorState()
    state.memory[PROGRAM_START : PROGRAM_START + len(rom_data)] = rom_data
    state.memory[FONT_START : FONT_START + len(FONT)] = FONT
    state.PC = PROGRAM_START
    state.rom_path = rom_path
    state.running = True
    return state


def run(state: EmulatorState) -> None:
    pygame.init()
    screen = pygame.display.set_mode((640, 320))
    clock = pygame.time.Clock()
    last_timer_ms = time.perf_counter() * 1000

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    state.running = not state.running
                    if state.error_message:
                        state.error_message = ""
                elif event.key == pygame.K_BACKSPACE:
                    reset_emulator(state)
                    state.running = True
                else:
                    input_mod.handle_keydown(event.key, state.key_state)
            elif event.type == pygame.KEYUP:
                input_mod.handle_keyup(event.key, state.key_state)

        if state.wait_key:
            for i, pressed in enumerate(state.key_state):
                if pressed:
                    state.V[state.wait_key_reg] = i
                    state.PC += 2
                    state.wait_key = False
                    break
        elif state.running and not state.error_message:
            try:
                cpu.execute(state, INSTRUCTIONS_PER_FRAME)
            except (ValueError, RuntimeError, IndexError) as e:
                state.error_message = str(e)
                state.running = False

        now_ms = time.perf_counter() * 1000
        last_timer_ms = timer.tick(state, now_ms, last_timer_ms)

        display.render(screen, state.display_buffer, state.error_message)

        audio.update(state.sound_timer)

        clock.tick(FRAME_SYNC_HZ)


def reset_emulator(state: EmulatorState) -> None:
    with open(state.rom_path, "rb") as f:
        rom_data = f.read()
    new_state = init(bytearray(rom_data), state.rom_path)
    state.memory = new_state.memory
    state.V = new_state.V
    state.I = new_state.I
    state.PC = new_state.PC
    state.SP = new_state.SP
    state.stack = new_state.stack
    state.delay_timer = new_state.delay_timer
    state.sound_timer = new_state.sound_timer
    state.display_buffer = new_state.display_buffer
    state.key_state = new_state.key_state
    state.running = True
    state.error_message = ""
    state.wait_key = new_state.wait_key
    state.wait_key_reg = new_state.wait_key_reg
