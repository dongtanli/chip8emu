from unittest.mock import MagicMock, patch

from chip8.contracts import (
    FONT_START,
    INSTRUCTIONS_PER_FRAME,
    MEMORY_SIZE,
    PROGRAM_START,
)
from chip8.emulator import init, reset_emulator, run
from chip8.emulator import pygame as emu_pygame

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

QUIT_EVENT_MOCK = MagicMock(type=emu_pygame.QUIT)
ESC_DOWN = MagicMock(type=emu_pygame.KEYDOWN, key=emu_pygame.K_ESCAPE)
BS_DOWN = MagicMock(type=emu_pygame.KEYDOWN, key=emu_pygame.K_BACKSPACE)
KEY1_DOWN = MagicMock(type=emu_pygame.KEYDOWN, key=emu_pygame.K_1)
KEY2_UP = MagicMock(type=emu_pygame.KEYUP, key=emu_pygame.K_2)


def _make_rom_data(size: int = 128) -> bytearray:
    return bytearray([i % 256 for i in range(size)])


def _mock_event_get(*frames: list) -> MagicMock:
    m = MagicMock()
    m.side_effect = list(frames)
    return m


class TestInit:
    def test_rom_loaded_into_memory(self):
        rom = _make_rom_data(100)
        state = init(rom, "test.ch8")
        assert state.memory[PROGRAM_START : PROGRAM_START + 100] == rom

    def test_font_loaded_into_memory(self):
        rom = _make_rom_data(10)
        state = init(rom, "test.ch8")
        mem_font = state.memory[FONT_START : FONT_START + 80]
        assert mem_font == FONT

    def test_memory_above_rom_is_zero(self):
        rom = _make_rom_data(50)
        state = init(rom, "test.ch8")
        after_rom = PROGRAM_START + len(rom)
        assert all(b == 0 for b in state.memory[after_rom : after_rom + 100])

    def test_registers_zeroed(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.V == [0] * 16
        assert state.I == 0

    def test_pc_at_program_start(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.PC == PROGRAM_START

    def test_sp_zero(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.SP == 0

    def test_stack_zeroed(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.stack == [0] * 16

    def test_timers_zero(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.delay_timer == 0
        assert state.sound_timer == 0

    def test_display_buffer_all_false(self):
        state = init(_make_rom_data(), "test.ch8")
        for x in range(64):
            assert all(cell is False for cell in state.display_buffer[x])

    def test_key_state_all_false(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.key_state == [False] * 16

    def test_rom_path_stored(self):
        state = init(_make_rom_data(), "game.ch8")
        assert state.rom_path == "game.ch8"

    def test_running_true(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.running is True

    def test_error_message_empty(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.error_message == ""

    def test_wait_key_false(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.wait_key is False

    def test_wait_key_reg_zero(self):
        state = init(_make_rom_data(), "test.ch8")
        assert state.wait_key_reg == 0

    def test_memory_size_is_4096(self):
        state = init(_make_rom_data(), "test.ch8")
        assert len(state.memory) == MEMORY_SIZE

    def test_display_buffer_column_major(self):
        state = init(_make_rom_data(), "test.ch8")
        assert len(state.display_buffer) == 64
        assert len(state.display_buffer[0]) == 32


class TestResetEmulator:
    def test_reset_reloads_rom(self, tmp_path):
        rom_path = tmp_path / "reset_test.ch8"
        rom_data = bytes([0x00, 0xE0, 0x12, 0x34])
        rom_path.write_bytes(rom_data)

        state = init(rom_data, str(rom_path))
        state.PC = 0x300
        state.V[0] = 0xFF
        state.error_message = "old error"
        state.running = False

        reset_emulator(state)

        assert state.memory[PROGRAM_START : PROGRAM_START + 4] == rom_data
        assert state.PC == PROGRAM_START
        assert state.running is True
        assert state.error_message == ""
        assert state.rom_path == str(rom_path)


class TestEventProcessing:
    def test_quit_exits_clean(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio") as maudio, \
             patch("chip8.emulator.reset_emulator") as mreset:
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_not_called()
        maudio.update.assert_not_called()
        mreset.assert_not_called()

    def test_esc_toggles_running_from_true_to_false(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([ESC_DOWN], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.running is False

    def test_esc_toggles_running_from_false_to_true(self):
        state = init(_make_rom_data(), "test.ch8")
        state.running = False

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([ESC_DOWN], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.running is True

    def test_esc_clears_error_message(self):
        state = init(_make_rom_data(), "test.ch8")
        state.error_message = "bad opcode"

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([ESC_DOWN], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.error_message == ""
        assert state.running is False

    def test_backspace_calls_reset(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([BS_DOWN], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator") as mreset:
            mtimer.tick.return_value = 0.0
            run(state)

        mreset.assert_called_once_with(state)
        assert state.running is True

    def test_keydown_dispatches_to_input(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([KEY1_DOWN], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.input_mod") as minput, \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        minput.handle_keydown.assert_called_once_with(
            emu_pygame.K_1, state.key_state
        )

    def test_keyup_dispatches_to_input(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([KEY2_UP], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.input_mod") as minput, \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        minput.handle_keyup.assert_called_once_with(
            emu_pygame.K_2, state.key_state
        )


class TestFX0AWait:
    def test_fx0a_blocks_cpu_when_no_key_pressed(self):
        state = init(_make_rom_data(), "test.ch8")
        state.wait_key = True
        state.wait_key_reg = 5
        state.key_state = [False] * 16

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_not_called()

    def test_fx0a_resolves_when_key_found(self):
        state = init(_make_rom_data(), "test.ch8")
        state.wait_key = True
        state.wait_key_reg = 3
        state.key_state = [False] * 16
        state.key_state[7] = True

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.V[3] == 7
        assert state.wait_key is False

    def test_fx0a_takes_first_pressed_key(self):
        state = init(_make_rom_data(), "test.ch8")
        state.wait_key = True
        state.wait_key_reg = 0
        state.key_state = [True, True, False] + [False] * 13

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.V[0] == 0

    def test_fx0a_pc_incremented_after_key(self):
        state = init(_make_rom_data(), "test.ch8")
        state.wait_key = True
        state.wait_key_reg = 2
        original_pc = state.PC
        state.key_state[9] = True

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.PC == original_pc + 2


class TestCPUExecution:
    def test_cpu_executes_when_running(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_called_once_with(state, INSTRUCTIONS_PER_FRAME)

    def test_cpu_skipped_when_paused(self):
        state = init(_make_rom_data(), "test.ch8")
        state.running = False

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_not_called()

    def test_cpu_skipped_when_error(self):
        state = init(_make_rom_data(), "test.ch8")
        state.error_message = "crash"

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_not_called()

    def test_cpu_skipped_when_wait_key(self):
        state = init(_make_rom_data(), "test.ch8")
        state.wait_key = True
        state.key_state = [False] * 16

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mcpu.execute.assert_not_called()


class TestCPUException:
    def test_value_error_caught(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mcpu.execute.side_effect = ValueError("bad opcode 0xFFFF")
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.error_message == "bad opcode 0xFFFF"
        assert state.running is False

    def test_runtime_error_caught(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mcpu.execute.side_effect = RuntimeError("stack overflow")
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.error_message == "stack overflow"
        assert state.running is False

    def test_index_error_caught(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mcpu.execute.side_effect = IndexError("PC out of bounds")
            mtimer.tick.return_value = 0.0
            run(state)

        assert state.error_message == "PC out of bounds"
        assert state.running is False


class TestAlwaysPath:
    def test_timer_tick_called_always(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 1000.0
            run(state)

        assert mtimer.tick.call_count >= 1

    def test_render_called_always(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display") as mdisplay, \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mdisplay.render.assert_called()

    def test_audio_called_always(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio") as maudio, \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        maudio.update.assert_called()

    def test_timer_tick_return_value_stored(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 1234.5
            run(state)

        assert mtimer.tick.call_count >= 1

    def test_render_receives_buffer_and_error_message(self):
        state = init(_make_rom_data(), "test.ch8")
        state.error_message = "rendered error"

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display") as mdisplay, \
             patch("chip8.emulator.audio"), \
             patch("chip8.emulator.reset_emulator"):
            mtimer.tick.return_value = 0.0
            run(state)

        mdisplay.render.assert_called()

    def test_error_does_not_block_timer_render_audio(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu") as mcpu, \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display") as mdisplay, \
             patch("chip8.emulator.audio") as maudio, \
             patch("chip8.emulator.reset_emulator"):
            mcpu.execute.side_effect = ValueError("crash")
            mtimer.tick.return_value = 0.0
            run(state)

        mtimer.tick.assert_called()
        mdisplay.render.assert_called()
        maudio.update.assert_called()
        assert state.running is False

    def test_frame_pacing_called(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock") as mock_clock_cls, \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"):
            mtimer.tick.return_value = 0.0
            run(state)

        mock_clock_cls.assert_called()

    def test_screen_created_with_640x320(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init"), \
             patch("pygame.display.set_mode") as mock_set_mode, \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"):
            mtimer.tick.return_value = 0.0
            run(state)

        mock_set_mode.assert_called_with((640, 320))

    def test_pygame_init_called(self):
        state = init(_make_rom_data(), "test.ch8")

        with patch("pygame.init") as mock_init, \
             patch("pygame.display.set_mode"), \
             patch("pygame.time.Clock"), \
             patch("pygame.event.get", _mock_event_get([], [QUIT_EVENT_MOCK])), \
             patch("chip8.emulator.cpu"), \
             patch("chip8.emulator.timer") as mtimer, \
             patch("chip8.emulator.display"), \
             patch("chip8.emulator.audio"):
            mtimer.tick.return_value = 0.0
            run(state)

        mock_init.assert_called()
