import pytest

from chip8.emulator import EmulatorState
from chip8.timer import tick

INTERVAL_MS = 1000.0 / 60.0


def test_no_decrement_below_16ms() -> None:
    state = EmulatorState(delay_timer=5, sound_timer=3)
    result = tick(state, now_ms=15.0, last_ms=0.0)
    assert state.delay_timer == 5
    assert state.sound_timer == 3
    assert result == pytest.approx(0.0)


def test_single_decrement_at_17ms() -> None:
    state = EmulatorState(delay_timer=5, sound_timer=3)
    result = tick(state, now_ms=17.0, last_ms=0.0)
    assert state.delay_timer == 4
    assert state.sound_timer == 2
    assert result == pytest.approx(INTERVAL_MS)


def test_multiple_decrements_at_50ms() -> None:
    state = EmulatorState(delay_timer=5, sound_timer=3)
    result = tick(state, now_ms=50.0, last_ms=0.0)
    assert state.delay_timer == 2
    assert state.sound_timer == 0
    assert result == pytest.approx(3.0 * INTERVAL_MS)


def test_timer_never_negative() -> None:
    state = EmulatorState(delay_timer=1, sound_timer=1)
    result = tick(state, now_ms=50.0, last_ms=0.0)
    assert state.delay_timer == 0
    assert state.sound_timer == 0
    assert result == pytest.approx(3.0 * INTERVAL_MS)


def test_tick_returns_float() -> None:
    state = EmulatorState(delay_timer=0, sound_timer=0)
    result = tick(state, now_ms=0.0, last_ms=0.0)
    assert isinstance(result, float)
    assert result == pytest.approx(0.0)
