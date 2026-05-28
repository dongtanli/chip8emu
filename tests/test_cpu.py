from unittest.mock import patch

import pytest

from chip8.contracts import FONT_SET_BYTE_HEIGHT, FONT_START, PROGRAM_START
from chip8.cpu import execute
from chip8.emulator import EmulatorState


def _make_state() -> EmulatorState:
    return EmulatorState.new()


def _write_opcode(state: EmulatorState, opcode: int) -> None:
    state.memory[state.PC] = (opcode >> 8) & 0xFF
    state.memory[state.PC + 1] = opcode & 0xFF


class TestFlowControl:
    def test_00E0_cls(self):
        state = _make_state()
        state.display_buffer[10][5] = True
        state.display_buffer[63][31] = True
        _write_opcode(state, 0x00E0)
        execute(state, 1)
        for x in range(64):
            for y in range(32):
                assert not state.display_buffer[x][y]

    def test_00EE_ret(self):
        state = _make_state()
        state.stack[0] = 0x300
        state.SP = 1
        _write_opcode(state, 0x00EE)
        execute(state, 1)
        assert state.PC == 0x300
        assert state.SP == 0

    def test_00EE_ret_underflow(self):
        state = _make_state()
        state.SP = 0
        _write_opcode(state, 0x00EE)
        with pytest.raises(RuntimeError):
            execute(state, 1)

    def test_1NNN_jp(self):
        state = _make_state()
        _write_opcode(state, 0x1567)
        execute(state, 1)
        assert state.PC == 0x0567

    def test_2NNN_call(self):
        state = _make_state()
        original_pc = state.PC
        _write_opcode(state, 0x2ABC)
        execute(state, 1)
        assert state.PC == 0x0ABC
        assert state.SP == 1
        assert state.stack[0] == original_pc + 2

    def test_BNNN_jp_v0_modern(self):
        state = _make_state()
        state.V[0] = 0x10
        _write_opcode(state, 0xB300)
        execute(state, 1)
        assert state.PC == 0x0310


class TestSkipOpcodes:
    def test_3XNN_se_vx_byte_equal(self):
        state = _make_state()
        state.V[3] = 0xAB
        _write_opcode(state, 0x33AB)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_3XNN_se_vx_byte_not_equal(self):
        state = _make_state()
        state.V[3] = 0xAB
        _write_opcode(state, 0x33CD)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2

    def test_4XNN_sne_vx_byte_not_equal(self):
        state = _make_state()
        state.V[4] = 0x10
        _write_opcode(state, 0x44FF)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_4XNN_sne_vx_byte_equal(self):
        state = _make_state()
        state.V[4] = 0xFF
        _write_opcode(state, 0x44FF)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2

    def test_5XY0_se_vx_vy_equal(self):
        state = _make_state()
        state.V[5] = 0x42
        state.V[0xA] = 0x42
        _write_opcode(state, 0x55A0)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_5XY0_se_vx_vy_not_equal(self):
        state = _make_state()
        state.V[5] = 0x42
        state.V[0xA] = 0x99
        _write_opcode(state, 0x55A0)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2

    def test_9XY0_sne_vx_vy_not_equal(self):
        state = _make_state()
        state.V[9] = 0x11
        state.V[0xB] = 0x22
        _write_opcode(state, 0x99B0)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_9XY0_sne_vx_vy_equal(self):
        state = _make_state()
        state.V[9] = 0x11
        state.V[0xB] = 0x11
        _write_opcode(state, 0x99B0)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2


class TestRegisterMemoryOpcodes:
    def test_6XNN_ld_vx_byte(self):
        state = _make_state()
        _write_opcode(state, 0x6A42)
        execute(state, 1)
        assert state.V[0xA] == 0x42

    def test_7XNN_add_vx_byte(self):
        state = _make_state()
        state.V[7] = 0x10
        _write_opcode(state, 0x7705)
        execute(state, 1)
        assert state.V[7] == 0x15

    def test_7XNN_add_vx_byte_wrap(self):
        state = _make_state()
        state.V[7] = 0xFF
        _write_opcode(state, 0x7702)
        execute(state, 1)
        assert state.V[7] == 0x01

    def test_ANNN_ld_i(self):
        state = _make_state()
        _write_opcode(state, 0xA123)
        execute(state, 1)
        assert state.I == 0x0123


class TestArithmeticLogic:
    def test_8XY0_ld_vx_vy(self):
        state = _make_state()
        state.V[0xB] = 0x88
        _write_opcode(state, 0x83B0)
        execute(state, 1)
        assert state.V[3] == 0x88

    def test_8XY1_or(self):
        state = _make_state()
        state.V[8] = 0xF0
        state.V[1] = 0x0F
        _write_opcode(state, 0x8811)
        execute(state, 1)
        assert state.V[8] == 0xFF

    def test_8XY2_and(self):
        state = _make_state()
        state.V[8] = 0xF0
        state.V[2] = 0xFF
        _write_opcode(state, 0x8822)
        execute(state, 1)
        assert state.V[8] == 0xF0

    def test_8XY3_xor(self):
        state = _make_state()
        state.V[8] = 0xF0
        state.V[3] = 0x0F
        _write_opcode(state, 0x8833)
        execute(state, 1)
        assert state.V[8] == 0xFF

    def test_8XY4_add_no_carry(self):
        state = _make_state()
        state.V[8] = 0x10
        state.V[4] = 0x20
        state.V[0xF] = 9
        _write_opcode(state, 0x8844)
        execute(state, 1)
        assert state.V[8] == 0x30
        assert state.V[0xF] == 0

    def test_8XY4_add_with_carry(self):
        state = _make_state()
        state.V[8] = 0xFF
        state.V[4] = 0x01
        state.V[0xF] = 9
        _write_opcode(state, 0x8844)
        execute(state, 1)
        assert state.V[8] == 0x00
        assert state.V[0xF] == 1

    def test_8XY5_sub_no_borrow(self):
        state = _make_state()
        state.V[8] = 0x30
        state.V[5] = 0x10
        state.V[0xF] = 0
        _write_opcode(state, 0x8855)
        execute(state, 1)
        assert state.V[8] == 0x20
        assert state.V[0xF] == 1

    def test_8XY5_sub_with_borrow(self):
        state = _make_state()
        state.V[8] = 0x10
        state.V[5] = 0x30
        state.V[0xF] = 0
        _write_opcode(state, 0x8855)
        execute(state, 1)
        assert state.V[8] == 0xE0
        assert state.V[0xF] == 0

    def test_8XY6_shr_lsb_zero(self):
        state = _make_state()
        state.V[8] = 0x04
        state.V[6] = 0xFF
        _write_opcode(state, 0x8866)
        execute(state, 1)
        assert state.V[8] == 0x02
        assert state.V[0xF] == 0

    def test_8XY6_shr_lsb_one(self):
        state = _make_state()
        state.V[8] = 0x03
        state.V[6] = 0xFF
        _write_opcode(state, 0x8866)
        execute(state, 1)
        assert state.V[8] == 0x01
        assert state.V[0xF] == 1

    def test_8XY6_shr_ignores_vy(self):
        state = _make_state()
        state.V[8] = 0x04
        state.V[6] = 0xFF
        _write_opcode(state, 0x8866)
        execute(state, 1)
        assert state.V[6] == 0xFF

    def test_8XY7_subn_no_borrow(self):
        state = _make_state()
        state.V[8] = 0x10
        state.V[7] = 0x30
        state.V[0xF] = 0
        _write_opcode(state, 0x8877)
        execute(state, 1)
        assert state.V[8] == 0x20
        assert state.V[0xF] == 1

    def test_8XY7_subn_with_borrow(self):
        state = _make_state()
        state.V[8] = 0x30
        state.V[7] = 0x10
        state.V[0xF] = 0
        _write_opcode(state, 0x8877)
        execute(state, 1)
        assert state.V[8] == 0xE0
        assert state.V[0xF] == 0

    def test_8XYE_shl_msb_zero(self):
        state = _make_state()
        state.V[8] = 0x7F
        state.V[0xE] = 0xFF
        _write_opcode(state, 0x88EE)
        execute(state, 1)
        assert state.V[8] == 0xFE
        assert state.V[0xF] == 0

    def test_8XYE_shl_msb_one(self):
        state = _make_state()
        state.V[8] = 0x80
        state.V[0xE] = 0xFF
        _write_opcode(state, 0x88EE)
        execute(state, 1)
        assert state.V[8] == 0x00
        assert state.V[0xF] == 1

    def test_8XYE_shl_ignores_vy(self):
        state = _make_state()
        state.V[8] = 0x01
        state.V[0xE] = 0xFF
        _write_opcode(state, 0x88EE)
        execute(state, 1)
        assert state.V[0xE] == 0xFF


class TestDRW:
    def test_DXYN_drw_no_collision(self):
        state = _make_state()
        state.I = 0x500
        state.V[0xD] = 5
        state.V[0x1] = 10
        state.memory[0x500] = 0b10000000
        state.memory[0x501] = 0b01000000
        _write_opcode(state, 0xDD12)
        execute(state, 1)
        assert state.display_buffer[5][10]
        assert state.display_buffer[6][11]
        assert state.V[0xF] == 0

    def test_DXYN_drw_with_collision(self):
        state = _make_state()
        state.I = 0x500
        state.V[0xD] = 5
        state.V[0x1] = 10
        state.display_buffer[5][10] = True
        state.memory[0x500] = 0b10000000
        _write_opcode(state, 0xDD11)
        execute(state, 1)
        assert not state.display_buffer[5][10]
        assert state.V[0xF] == 1

    def test_DXYN_drw_wrap_x(self):
        state = _make_state()
        state.I = 0x500
        state.V[0xD] = 62
        state.V[0x1] = 0
        state.memory[0x500] = 0b11111111
        _write_opcode(state, 0xDD11)
        execute(state, 1)
        assert state.display_buffer[62][0]
        assert state.display_buffer[63][0]
        assert state.display_buffer[0][0]
        assert state.display_buffer[5][0]

    def test_DXYN_drw_wrap_y(self):
        state = _make_state()
        state.I = 0x500
        state.V[0xD] = 0
        state.V[0x1] = 30
        state.memory[0x500] = 0b10000000
        state.memory[0x501] = 0b10000000
        state.memory[0x502] = 0b10000000
        _write_opcode(state, 0xDD13)
        execute(state, 1)
        assert state.display_buffer[0][30]
        assert state.display_buffer[0][31]
        assert state.display_buffer[0][0]


class TestKeyOpcodes:
    def test_EX9E_skp_pressed(self):
        state = _make_state()
        state.V[0xE] = 0x5
        state.key_state[0x5] = True
        _write_opcode(state, 0xEE9E)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_EX9E_skp_not_pressed(self):
        state = _make_state()
        state.V[0xE] = 0x5
        state.key_state[0x5] = False
        _write_opcode(state, 0xEE9E)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2

    def test_EXA1_sknp_not_pressed(self):
        state = _make_state()
        state.V[0xE] = 0x5
        state.key_state[0x5] = False
        _write_opcode(state, 0xEEA1)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 4

    def test_EXA1_sknp_pressed(self):
        state = _make_state()
        state.V[0xE] = 0x5
        state.key_state[0x5] = True
        _write_opcode(state, 0xEEA1)
        execute(state, 1)
        assert state.PC == PROGRAM_START + 2


class TestTimerOpcodes:
    def test_FX07_ld_vx_dt(self):
        state = _make_state()
        state.delay_timer = 0x2A
        _write_opcode(state, 0xF307)
        execute(state, 1)
        assert state.V[3] == 0x2A

    def test_FX0A_ld_vx_k(self):
        state = _make_state()
        original_pc = state.PC
        _write_opcode(state, 0xF50A)
        execute(state, 1)
        assert state.wait_key is True
        assert state.wait_key_reg == 5
        assert state.PC == original_pc

    def test_FX15_ld_dt_vx(self):
        state = _make_state()
        state.V[0xF] = 0x3C
        _write_opcode(state, 0xFF15)
        execute(state, 1)
        assert state.delay_timer == 0x3C

    def test_FX18_ld_st_vx(self):
        state = _make_state()
        state.V[0xF] = 0x18
        _write_opcode(state, 0xFF18)
        execute(state, 1)
        assert state.sound_timer == 0x18


class TestMemoryAccessOpcodes:
    def test_FX1E_add_i_vx(self):
        state = _make_state()
        state.I = 0x200
        state.V[1] = 0x10
        _write_opcode(state, 0xF11E)
        execute(state, 1)
        assert state.I == 0x0210

    def test_FX29_ld_f_vx(self):
        state = _make_state()
        state.V[2] = 0xA
        _write_opcode(state, 0xF229)
        execute(state, 1)
        expected = FONT_START + 0xA * FONT_SET_BYTE_HEIGHT
        assert state.I == expected

    def test_FX33_ld_b_vx(self):
        state = _make_state()
        state.V[3] = 123
        state.I = 0x600
        _write_opcode(state, 0xF333)
        execute(state, 1)
        assert state.memory[0x600] == 1
        assert state.memory[0x601] == 2
        assert state.memory[0x602] == 3

    def test_FX33_ld_b_vx_zero(self):
        state = _make_state()
        state.V[3] = 0
        state.I = 0x600
        _write_opcode(state, 0xF333)
        execute(state, 1)
        assert state.memory[0x600] == 0
        assert state.memory[0x601] == 0
        assert state.memory[0x602] == 0

    def test_FX33_ld_b_vx_max(self):
        state = _make_state()
        state.V[3] = 255
        state.I = 0x600
        _write_opcode(state, 0xF333)
        execute(state, 1)
        assert state.memory[0x600] == 2
        assert state.memory[0x601] == 5
        assert state.memory[0x602] == 5

    def test_FX55_ld_i_vx_modern(self):
        state = _make_state()
        state.I = 0x600
        for i in range(10):
            state.V[i] = i * 10
        _write_opcode(state, 0xF955)
        execute(state, 1)
        for i in range(10):
            assert state.memory[0x600 + i] == i * 10
        assert state.I == 0x600

    def test_FX55_ld_i_vx_modern_all(self):
        state = _make_state()
        state.I = 0x600
        for i in range(16):
            state.V[i] = 0xAA
        _write_opcode(state, 0xFF55)
        execute(state, 1)
        for i in range(16):
            assert state.memory[0x600 + i] == 0xAA
        assert state.I == 0x600

    def test_FX65_ld_vx_i_modern(self):
        state = _make_state()
        state.I = 0x600
        for i in range(10):
            state.memory[0x600 + i] = (i + 1) * 5
        _write_opcode(state, 0xF965)
        execute(state, 1)
        for i in range(10):
            assert state.V[i] == (i + 1) * 5
        assert state.I == 0x600

    def test_FX65_ld_vx_i_modern_all(self):
        state = _make_state()
        state.I = 0x600
        for i in range(16):
            state.memory[0x600 + i] = 0xBB
        _write_opcode(state, 0xFF65)
        execute(state, 1)
        for i in range(16):
            assert state.V[i] == 0xBB
        assert state.I == 0x600


class TestRandom:
    def test_CXNN_rnd(self):
        state = _make_state()
        _write_opcode(state, 0xCCFF)
        with patch("random.randint", return_value=0xAB):
            execute(state, 1)
        assert state.V[0xC] == 0xAB

    def test_CXNN_rnd_masked(self):
        state = _make_state()
        _write_opcode(state, 0xCC0F)
        with patch("random.randint", return_value=0xFF):
            execute(state, 1)
        assert state.V[0xC] == 0x0F


class TestErrorHandling:
    def test_unknown_opcode(self):
        state = _make_state()
        _write_opcode(state, 0xFFFF)
        with pytest.raises(ValueError, match="Unknown opcode"):
            execute(state, 1)

    def test_stack_overflow(self):
        state = _make_state()
        state.SP = 16
        _write_opcode(state, 0x2300)
        with pytest.raises(RuntimeError):
            execute(state, 1)

    def test_pc_out_of_bounds_on_fetch(self):
        state = _make_state()
        state.PC = 0x1000
        with pytest.raises(IndexError):
            execute(state, 1)

    def test_pc_out_of_bounds_after_jump(self):
        state = _make_state()
        _write_opcode(state, 0x1FFF)
        with pytest.raises(IndexError):
            execute(state, 1)

    def test_multiple_cycles(self):
        state = _make_state()
        state.memory[0x200] = 0x61
        state.memory[0x201] = 0x10
        state.memory[0x202] = 0x62
        state.memory[0x203] = 0x10
        state.memory[0x204] = 0x63
        state.memory[0x205] = 0x10
        execute(state, 3)
        assert state.V[1] == 0x10
        assert state.V[2] == 0x10
        assert state.V[3] == 0x10

    def test_ret_with_sp_zero(self):
        state = _make_state()
        state.SP = 0
        _write_opcode(state, 0x00EE)
        with pytest.raises(RuntimeError):
            execute(state, 1)

    def test_call_at_max_sp(self):
        state = _make_state()
        state.SP = 16
        _write_opcode(state, 0x2300)
        with pytest.raises(RuntimeError):
            execute(state, 1)

    def test_unknown_opcode_in_zero_page(self):
        state = _make_state()
        _write_opcode(state, 0x0001)
        with pytest.raises(ValueError, match="Unknown opcode"):
            execute(state, 1)

    def test_unknown_opcode_in_8000_range(self):
        state = _make_state()
        _write_opcode(state, 0x8008)
        with pytest.raises(ValueError, match="Unknown opcode"):
            execute(state, 1)

    def test_unknown_opcode_in_E000_range(self):
        state = _make_state()
        state.V[0] = 0
        _write_opcode(state, 0xE001)
        with pytest.raises(ValueError, match="Unknown opcode"):
            execute(state, 1)

    def test_unknown_opcode_in_F000_range(self):
        state = _make_state()
        state.V[0] = 0
        _write_opcode(state, 0xF001)
        with pytest.raises(ValueError, match="Unknown opcode"):
            execute(state, 1)
