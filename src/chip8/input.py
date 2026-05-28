import time

import pygame

from .contracts import KEY_REPEAT_GUARD_MS

KEY_MAP: dict[int, int] = {
    pygame.K_1: 0x1,
    pygame.K_2: 0x2,
    pygame.K_3: 0x3,
    pygame.K_4: 0xC,
    pygame.K_q: 0x4,
    pygame.K_w: 0x5,
    pygame.K_e: 0x6,
    pygame.K_r: 0xD,
    pygame.K_a: 0x7,
    pygame.K_s: 0x8,
    pygame.K_d: 0x9,
    pygame.K_f: 0xE,
    pygame.K_z: 0xA,
    pygame.K_x: 0x0,
    pygame.K_c: 0xB,
    pygame.K_v: 0xF,
}

_last_press_time: dict[int, float] = {}


def handle_keydown(pygame_key: int, key_state: list[bool]) -> None:
    chip8_key = KEY_MAP.get(pygame_key)
    if chip8_key is None:
        return
    now = time.perf_counter() * 1000
    last = _last_press_time.get(chip8_key, 0.0)
    if now - last >= KEY_REPEAT_GUARD_MS:
        key_state[chip8_key] = True
        _last_press_time[chip8_key] = now


def handle_keyup(pygame_key: int, key_state: list[bool]) -> None:
    chip8_key = KEY_MAP.get(pygame_key)
    if chip8_key is None:
        return
    key_state[chip8_key] = False
