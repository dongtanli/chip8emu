import time
from unittest.mock import patch

import pygame
import pytest

import chip8.input as _input
from chip8.contracts import KEY_REPEAT_GUARD_MS, KEYPAD_SIZE
from chip8.input import KEY_MAP, handle_keydown, handle_keyup

_DEBOUNCE_S = KEY_REPEAT_GUARD_MS / 1000.0


@pytest.fixture(autouse=True)
def _clear_debounce():
    _input._last_press_time.clear()


class TestKeyMap:
    def test_has_16_entries(self):
        assert len(KEY_MAP) == KEYPAD_SIZE

    def test_1_maps_to_0x1(self):
        assert KEY_MAP[pygame.K_1] == 0x1

    def test_2_maps_to_0x2(self):
        assert KEY_MAP[pygame.K_2] == 0x2

    def test_3_maps_to_0x3(self):
        assert KEY_MAP[pygame.K_3] == 0x3

    def test_4_maps_to_0xc(self):
        assert KEY_MAP[pygame.K_4] == 0xC

    def test_q_maps_to_0x4(self):
        assert KEY_MAP[pygame.K_q] == 0x4

    def test_w_maps_to_0x5(self):
        assert KEY_MAP[pygame.K_w] == 0x5

    def test_e_maps_to_0x6(self):
        assert KEY_MAP[pygame.K_e] == 0x6

    def test_r_maps_to_0xd(self):
        assert KEY_MAP[pygame.K_r] == 0xD

    def test_a_maps_to_0x7(self):
        assert KEY_MAP[pygame.K_a] == 0x7

    def test_s_maps_to_0x8(self):
        assert KEY_MAP[pygame.K_s] == 0x8

    def test_d_maps_to_0x9(self):
        assert KEY_MAP[pygame.K_d] == 0x9

    def test_f_maps_to_0xe(self):
        assert KEY_MAP[pygame.K_f] == 0xE

    def test_z_maps_to_0xa(self):
        assert KEY_MAP[pygame.K_z] == 0xA

    def test_x_maps_to_0x0(self):
        assert KEY_MAP[pygame.K_x] == 0x0

    def test_c_maps_to_0xb(self):
        assert KEY_MAP[pygame.K_c] == 0xB

    def test_v_maps_to_0xf(self):
        assert KEY_MAP[pygame.K_v] == 0xF


class TestHandleKeydown:
    def test_press_valid_key_sets_key_state(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True
        assert key_state.count(True) == 1

    def test_press_v_sets_key_state(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_v, key_state)
        assert key_state[0xF] is True

    def test_press_non_game_key_has_no_effect(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_t, key_state)
        assert key_state == [False] * KEYPAD_SIZE

    def test_repeated_press_within_debounce_window_blocked(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

        key_state[0x1] = False
        with patch.object(time, "perf_counter", return_value=1.0 + _DEBOUNCE_S - 0.001):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is False

    def test_press_after_debounce_window_accepted(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

        key_state[0x1] = False
        with patch.object(time, "perf_counter", return_value=1.0 + _DEBOUNCE_S + 0.001):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

    def test_press_at_exact_debounce_boundary_accepted(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

        key_state[0x1] = False
        exact = 1.0 + _DEBOUNCE_S
        with patch.object(time, "perf_counter", return_value=exact):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

    def test_debounce_is_per_key_independent(self):
        key_state = [False] * KEYPAD_SIZE
        with patch.object(time, "perf_counter", return_value=1.0):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True

        after_debounce = 1.0 + _DEBOUNCE_S + 0.001
        with patch.object(time, "perf_counter", return_value=after_debounce):
            handle_keydown(pygame.K_2, key_state)
        assert key_state[0x2] is True

        key_state[0x1] = False
        with patch.object(time, "perf_counter", return_value=after_debounce):
            handle_keydown(pygame.K_1, key_state)
        assert key_state[0x1] is True


class TestHandleKeyup:
    def test_release_valid_key_clears_key_state(self):
        key_state = [False] * KEYPAD_SIZE
        key_state[0x1] = True
        handle_keyup(pygame.K_1, key_state)
        assert key_state[0x1] is False

    def test_release_non_game_key_has_no_effect(self):
        key_state = [False] * KEYPAD_SIZE
        key_state[0x5] = True
        handle_keyup(pygame.K_t, key_state)
        assert key_state[0x5] is True

    def test_release_updates_only_target_key(self):
        key_state = [False] * KEYPAD_SIZE
        key_state[0x1] = True
        key_state[0x2] = True
        handle_keyup(pygame.K_1, key_state)
        assert key_state[0x1] is False
        assert key_state[0x2] is True
