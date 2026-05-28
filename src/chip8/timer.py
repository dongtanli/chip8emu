from __future__ import annotations

from typing import TYPE_CHECKING

from chip8.contracts import TIMER_DECREMENT_HZ

if TYPE_CHECKING:
    from chip8.emulator import EmulatorState


def tick(state: EmulatorState, now_ms: float, last_ms: float) -> float:
    elapsed = now_ms - last_ms
    ticks = max(0, int(elapsed * TIMER_DECREMENT_HZ / 1000.0))
    for _ in range(ticks):
        if state.delay_timer > 0:
            state.delay_timer -= 1
        if state.sound_timer > 0:
            state.sound_timer -= 1
    return last_ms + ticks * (1000.0 / TIMER_DECREMENT_HZ)
