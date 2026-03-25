import sys
import os

# Ensure the project root is on the path so we can import cpu, config, etc.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from cpu import Chip8
from config import ROM_START, FONT_START, DISPLAY_WIDTH, DISPLAY_HEIGHT, Quirks


def make_cpu():
    """Create a fresh Chip8 instance for testing."""
    return Chip8()


def load_opcode(cpu, opcode, addr=ROM_START):
    """Write a 2-byte opcode into memory at the given address."""
    cpu.memory[addr] = (opcode >> 8) & 0xFF
    cpu.memory[addr + 1] = opcode & 0xFF


# ──────────────────── Flow Control ────────────────────


class TestCLS:
    def test_clears_display(self):
        cpu = make_cpu()
        cpu.display[0] = 1
        cpu.display[100] = 1
        load_opcode(cpu, 0x00E0)
        cpu.cycle()
        assert all(p == 0 for p in cpu.display)
        assert cpu.draw_flag is True


class TestRET:
    def test_returns_from_subroutine(self):
        cpu = make_cpu()
        cpu.stack[0] = 0x300
        cpu.sp = 1
        load_opcode(cpu, 0x00EE)
        cpu.cycle()
        assert cpu.pc == 0x300
        assert cpu.sp == 0


class TestJP:
    def test_jump(self):
        cpu = make_cpu()
        load_opcode(cpu, 0x1ABC)
        cpu.cycle()
        assert cpu.pc == 0xABC


class TestCALL:
    def test_call_subroutine(self):
        cpu = make_cpu()
        load_opcode(cpu, 0x2400)
        cpu.cycle()
        assert cpu.pc == 0x400
        assert cpu.sp == 1
        assert cpu.stack[0] == ROM_START + 2  # return address


# ──────────────────── Skip Instructions ────────────────────


class TestSE_Vx_byte:
    def test_skip_when_equal(self):
        cpu = make_cpu()
        cpu.V[0x5] = 0x42
        load_opcode(cpu, 0x3542)  # SE V5, 0x42
        cpu.cycle()
        assert cpu.pc == ROM_START + 4  # skipped

    def test_no_skip_when_not_equal(self):
        cpu = make_cpu()
        cpu.V[0x5] = 0x10
        load_opcode(cpu, 0x3542)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2  # not skipped


class TestSNE_Vx_byte:
    def test_skip_when_not_equal(self):
        cpu = make_cpu()
        cpu.V[0x5] = 0x10
        load_opcode(cpu, 0x4542)
        cpu.cycle()
        assert cpu.pc == ROM_START + 4

    def test_no_skip_when_equal(self):
        cpu = make_cpu()
        cpu.V[0x5] = 0x42
        load_opcode(cpu, 0x4542)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2


class TestSE_Vx_Vy:
    def test_skip_when_equal(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xAA
        cpu.V[0x2] = 0xAA
        load_opcode(cpu, 0x5120)
        cpu.cycle()
        assert cpu.pc == ROM_START + 4

    def test_no_skip_when_not_equal(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xAA
        cpu.V[0x2] = 0xBB
        load_opcode(cpu, 0x5120)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2


class TestSNE_Vx_Vy:
    def test_skip_when_not_equal(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xAA
        cpu.V[0x2] = 0xBB
        load_opcode(cpu, 0x9120)
        cpu.cycle()
        assert cpu.pc == ROM_START + 4

    def test_no_skip_when_equal(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xAA
        cpu.V[0x2] = 0xAA
        load_opcode(cpu, 0x9120)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2


# ──────────────────── Register / Constant ────────────────────


class TestLD_Vx_byte:
    def test_load_byte(self):
        cpu = make_cpu()
        load_opcode(cpu, 0x63FF)  # LD V3, 0xFF
        cpu.cycle()
        assert cpu.V[0x3] == 0xFF


class TestADD_Vx_byte:
    def test_add_no_overflow(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x10
        load_opcode(cpu, 0x7105)  # ADD V1, 5
        cpu.cycle()
        assert cpu.V[0x1] == 0x15

    def test_add_wraps(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xFF
        load_opcode(cpu, 0x7102)  # ADD V1, 2
        cpu.cycle()
        assert cpu.V[0x1] == 0x01  # wraps, no VF change


class TestLD_I:
    def test_set_index(self):
        cpu = make_cpu()
        load_opcode(cpu, 0xA123)
        cpu.cycle()
        assert cpu.I == 0x123


class TestRND:
    def test_random_masked(self):
        cpu = make_cpu()
        load_opcode(cpu, 0xC10F)  # RND V1, 0x0F
        cpu.cycle()
        assert 0 <= cpu.V[0x1] <= 0x0F


# ──────────────────── ALU (8XY_) ────────────────────


class TestALU:
    def test_ld_vx_vy(self):
        cpu = make_cpu()
        cpu.V[0x2] = 0x42
        load_opcode(cpu, 0x8120)  # LD V1, V2
        cpu.cycle()
        assert cpu.V[0x1] == 0x42

    def test_or(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x0F
        cpu.V[0x2] = 0xF0
        load_opcode(cpu, 0x8121)
        cpu.cycle()
        assert cpu.V[0x1] == 0xFF
        assert cpu.V[0xF] == 0  # VF reset

    def test_and(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x0F
        cpu.V[0x2] = 0xFF
        load_opcode(cpu, 0x8122)
        cpu.cycle()
        assert cpu.V[0x1] == 0x0F
        assert cpu.V[0xF] == 0

    def test_xor(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xFF
        cpu.V[0x2] = 0x0F
        load_opcode(cpu, 0x8123)
        cpu.cycle()
        assert cpu.V[0x1] == 0xF0
        assert cpu.V[0xF] == 0

    def test_add_no_carry(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x10
        cpu.V[0x2] = 0x20
        load_opcode(cpu, 0x8124)
        cpu.cycle()
        assert cpu.V[0x1] == 0x30
        assert cpu.V[0xF] == 0

    def test_add_carry(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xFF
        cpu.V[0x2] = 0x02
        load_opcode(cpu, 0x8124)
        cpu.cycle()
        assert cpu.V[0x1] == 0x01
        assert cpu.V[0xF] == 1

    def test_sub_no_borrow(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x10
        cpu.V[0x2] = 0x05
        load_opcode(cpu, 0x8125)
        cpu.cycle()
        assert cpu.V[0x1] == 0x0B
        assert cpu.V[0xF] == 1  # no borrow

    def test_sub_borrow(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x05
        cpu.V[0x2] = 0x10
        load_opcode(cpu, 0x8125)
        cpu.cycle()
        assert cpu.V[0x1] == (0x05 - 0x10) & 0xFF
        assert cpu.V[0xF] == 0  # borrow

    def test_shr_quirk_on(self):
        """CHIP-48 mode: shift Vx in place."""
        cpu = make_cpu()
        cpu.V[0x1] = 0b00000011
        load_opcode(cpu, 0x8126)
        cpu.cycle()
        assert cpu.V[0x1] == 0b00000001
        assert cpu.V[0xF] == 1  # LSB was 1

    def test_shr_quirk_off(self):
        """Original mode: Vx = Vy >> 1."""
        quirks = Quirks()
        quirks.shift = False
        cpu = Chip8(quirks)
        cpu.V[0x2] = 0b00000110
        load_opcode(cpu, 0x8126)
        cpu.cycle()
        assert cpu.V[0x1] == 0b00000011
        assert cpu.V[0xF] == 0  # LSB of Vy was 0

    def test_subn(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x05
        cpu.V[0x2] = 0x10
        load_opcode(cpu, 0x8127)
        cpu.cycle()
        assert cpu.V[0x1] == 0x0B
        assert cpu.V[0xF] == 1  # no borrow (Vy >= Vx)

    def test_shl_quirk_on(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0b10000001
        load_opcode(cpu, 0x812E)
        cpu.cycle()
        assert cpu.V[0x1] == 0b00000010
        assert cpu.V[0xF] == 1  # MSB was 1

    def test_shl_quirk_off(self):
        quirks = Quirks()
        quirks.shift = False
        cpu = Chip8(quirks)
        cpu.V[0x2] = 0b01000000
        load_opcode(cpu, 0x812E)
        cpu.cycle()
        assert cpu.V[0x1] == 0b10000000
        assert cpu.V[0xF] == 0


# ──────────────────── Jump with offset ────────────────────


class TestJP_V0:
    def test_original_mode(self):
        cpu = make_cpu()
        cpu.V[0] = 0x10
        load_opcode(cpu, 0xB300)
        cpu.cycle()
        assert cpu.pc == 0x310

    def test_chip48_mode(self):
        quirks = Quirks()
        quirks.jump = True
        cpu = Chip8(quirks)
        cpu.V[0x3] = 0x10
        load_opcode(cpu, 0xB300)
        cpu.cycle()
        assert cpu.pc == 0x00 + 0x10  # XNN=0x00 part of NNN, + V3


# ──────────────────── Key Input ────────────────────


class TestSKP:
    def test_skip_if_pressed(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x5
        cpu.keypad[0x5] = True
        load_opcode(cpu, 0xE19E)
        cpu.cycle()
        assert cpu.pc == ROM_START + 4

    def test_no_skip_if_not_pressed(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x5
        load_opcode(cpu, 0xE19E)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2


class TestSKNP:
    def test_skip_if_not_pressed(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x5
        load_opcode(cpu, 0xE1A1)
        cpu.cycle()
        assert cpu.pc == ROM_START + 4

    def test_no_skip_if_pressed(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x5
        cpu.keypad[0x5] = True
        load_opcode(cpu, 0xE1A1)
        cpu.cycle()
        assert cpu.pc == ROM_START + 2


class TestFX0A:
    def test_waits_for_key(self):
        cpu = make_cpu()
        load_opcode(cpu, 0xF10A)  # LD V1, K
        cpu.cycle()
        assert cpu.waiting_for_key is True
        assert cpu.key_register == 0x1

        # Subsequent cycles should not advance PC
        old_pc = cpu.pc
        cpu.cycle()
        assert cpu.pc == old_pc

        # Press a key
        cpu.key_pressed(0xA)
        assert cpu.waiting_for_key is False
        assert cpu.V[0x1] == 0xA


# ──────────────────── Timers ────────────────────


class TestTimers:
    def test_delay_timer_read(self):
        cpu = make_cpu()
        cpu.delay_timer = 0x30
        load_opcode(cpu, 0xF107)
        cpu.cycle()
        assert cpu.V[0x1] == 0x30

    def test_delay_timer_set(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x20
        load_opcode(cpu, 0xF115)
        cpu.cycle()
        assert cpu.delay_timer == 0x20

    def test_sound_timer_set(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0x10
        load_opcode(cpu, 0xF118)
        cpu.cycle()
        assert cpu.sound_timer == 0x10

    def test_timers_decrement(self):
        cpu = make_cpu()
        cpu.delay_timer = 5
        cpu.sound_timer = 3
        cpu.update_timers()
        assert cpu.delay_timer == 4
        assert cpu.sound_timer == 2

    def test_timers_dont_go_negative(self):
        cpu = make_cpu()
        cpu.delay_timer = 0
        cpu.sound_timer = 0
        cpu.update_timers()
        assert cpu.delay_timer == 0
        assert cpu.sound_timer == 0

    def test_sound_active_flag(self):
        cpu = make_cpu()
        cpu.sound_timer = 1
        assert cpu.update_timers() is True
        assert cpu.update_timers() is False


# ──────────────────── Memory / Index ────────────────────


class TestADD_I:
    def test_add_i_vx(self):
        cpu = make_cpu()
        cpu.I = 0x100
        cpu.V[0x1] = 0x10
        load_opcode(cpu, 0xF11E)
        cpu.cycle()
        assert cpu.I == 0x110


class TestLD_F:
    def test_font_address(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0xA  # character 'A'
        load_opcode(cpu, 0xF129)
        cpu.cycle()
        assert cpu.I == FONT_START + 0xA * 5


class TestBCD:
    def test_bcd_conversion(self):
        cpu = make_cpu()
        cpu.V[0x1] = 254
        cpu.I = 0x300
        load_opcode(cpu, 0xF133)
        cpu.cycle()
        assert cpu.memory[0x300] == 2   # hundreds
        assert cpu.memory[0x301] == 5   # tens
        assert cpu.memory[0x302] == 4   # ones

    def test_bcd_zero(self):
        cpu = make_cpu()
        cpu.V[0x1] = 0
        cpu.I = 0x300
        load_opcode(cpu, 0xF133)
        cpu.cycle()
        assert cpu.memory[0x300] == 0
        assert cpu.memory[0x301] == 0
        assert cpu.memory[0x302] == 0


class TestLoadStore:
    def test_store_registers(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.V[0] = 0xAA
        cpu.V[1] = 0xBB
        cpu.V[2] = 0xCC
        load_opcode(cpu, 0xF255)  # Store V0-V2
        cpu.cycle()
        assert cpu.memory[0x300] == 0xAA
        assert cpu.memory[0x301] == 0xBB
        assert cpu.memory[0x302] == 0xCC
        # Modern quirk: I unchanged
        assert cpu.I == 0x300

    def test_load_registers(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.memory[0x300] = 0x11
        cpu.memory[0x301] = 0x22
        cpu.memory[0x302] = 0x33
        load_opcode(cpu, 0xF265)  # Load V0-V2
        cpu.cycle()
        assert cpu.V[0] == 0x11
        assert cpu.V[1] == 0x22
        assert cpu.V[2] == 0x33
        assert cpu.I == 0x300

    def test_store_original_quirk(self):
        quirks = Quirks()
        quirks.load_store = False
        cpu = Chip8(quirks)
        cpu.I = 0x300
        cpu.V[0] = 0xAA
        cpu.V[1] = 0xBB
        load_opcode(cpu, 0xF155)
        cpu.cycle()
        assert cpu.I == 0x302  # I += X + 1 = 2


# ──────────────────── Display (DXYN) ────────────────────


class TestDraw:
    def test_draw_sprite(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.memory[0x300] = 0b11110000  # 4 pixels on, 4 off
        cpu.V[0x0] = 0  # x
        cpu.V[0x1] = 0  # y
        load_opcode(cpu, 0xD011)  # Draw at (V0, V1), height 1
        cpu.cycle()
        assert cpu.display[0] == 1
        assert cpu.display[1] == 1
        assert cpu.display[2] == 1
        assert cpu.display[3] == 1
        assert cpu.display[4] == 0
        assert cpu.V[0xF] == 0  # no collision
        assert cpu.draw_flag is True

    def test_draw_collision(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.memory[0x300] = 0b10000000
        cpu.V[0x0] = 0
        cpu.V[0x1] = 0
        cpu.display[0] = 1  # Pixel already on
        load_opcode(cpu, 0xD011)
        cpu.cycle()
        assert cpu.display[0] == 0  # XOR'd off
        assert cpu.V[0xF] == 1  # collision

    def test_draw_wraps_coordinates(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.memory[0x300] = 0b10000000
        cpu.V[0x0] = 65  # wraps to 1
        cpu.V[0x1] = 33  # wraps to 1
        load_opcode(cpu, 0xD011)
        cpu.cycle()
        pixel_idx = 1 + 1 * DISPLAY_WIDTH  # (1, 1)
        assert cpu.display[pixel_idx] == 1

    def test_draw_clips_at_edge(self):
        cpu = make_cpu()
        cpu.I = 0x300
        cpu.memory[0x300] = 0xFF  # 8 pixels wide
        cpu.V[0x0] = 60  # starts at x=60, only 4 pixels fit
        cpu.V[0x1] = 0
        load_opcode(cpu, 0xD011)
        cpu.cycle()
        assert cpu.display[60] == 1
        assert cpu.display[61] == 1
        assert cpu.display[62] == 1
        assert cpu.display[63] == 1
        # Should NOT wrap to next row
        assert cpu.display[0] == 0


# ──────────────────── ROM Loading ────────────────────


class TestROMLoading:
    def test_load_rom(self, tmp_path):
        rom_file = tmp_path / "test.ch8"
        rom_file.write_bytes(bytes([0x12, 0x00, 0x00, 0xE0]))
        cpu = make_cpu()
        cpu.load_rom(str(rom_file))
        assert cpu.memory[ROM_START] == 0x12
        assert cpu.memory[ROM_START + 1] == 0x00
        assert cpu.memory[ROM_START + 2] == 0x00
        assert cpu.memory[ROM_START + 3] == 0xE0
