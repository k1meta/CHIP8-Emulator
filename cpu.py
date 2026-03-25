import random

from fontset import FONTSET
from config import (
    MEMORY_SIZE, ROM_START, FONT_START, STACK_SIZE,
    NUM_REGISTERS, NUM_KEYS, DISPLAY_WIDTH, DISPLAY_HEIGHT, Quirks,
)


class Chip8:
    def __init__(self, quirks=None):
        self.quirks = quirks or Quirks()
        self.reset()

    def reset(self):
        # Memory: 4 KB
        self.memory = bytearray(MEMORY_SIZE)

        # Registers: 16 general-purpose 8-bit (V0-VF)
        self.V = [0] * NUM_REGISTERS

        # Index register (16-bit) and program counter (16-bit)
        self.I = 0
        self.pc = ROM_START

        # Stack (16 levels) and stack pointer
        self.stack = [0] * STACK_SIZE
        self.sp = 0

        # Timers (8-bit, count down at 60 Hz)
        self.delay_timer = 0
        self.sound_timer = 0

        # Display: 64x32 monochrome (1D array)
        self.display = [0] * (DISPLAY_WIDTH * DISPLAY_HEIGHT)
        self.draw_flag = False

        # Keypad: 16 keys (0x0-0xF)
        self.keypad = [False] * NUM_KEYS

        # Waiting for key press (FX0A)
        self.waiting_for_key = False
        self.key_register = 0

        # Load font sprites into memory at 0x050
        for i, byte in enumerate(FONTSET):
            self.memory[FONT_START + i] = byte

    def load_rom(self, filepath):
        """Load a ROM file into memory starting at 0x200."""
        with open(filepath, "rb") as f:
            rom_data = f.read()

        max_size = MEMORY_SIZE - ROM_START
        if len(rom_data) > max_size:
            raise ValueError(
                f"ROM size ({len(rom_data)} bytes) exceeds available memory ({max_size} bytes)"
            )

        for i, byte in enumerate(rom_data):
            self.memory[ROM_START + i] = byte

    def fetch(self):
        """Fetch the next 2-byte opcode from memory at PC (big-endian)."""
        opcode = (self.memory[self.pc] << 8) | self.memory[self.pc + 1]
        self.pc += 2
        return opcode

    def cycle(self):
        """Execute one fetch-decode-execute cycle."""
        if self.waiting_for_key:
            return

        opcode = self.fetch()
        self._execute(opcode)

    def _execute(self, opcode):
        """Decode and execute a single opcode."""
        # Extract common fields
        nnn = opcode & 0x0FFF       # 12-bit address
        nn = opcode & 0x00FF        # 8-bit constant
        n = opcode & 0x000F         # 4-bit constant (nibble)
        x = (opcode & 0x0F00) >> 8  # register index X
        y = (opcode & 0x00F0) >> 4  # register index Y

        first = opcode & 0xF000

        if first == 0x0000:
            if opcode == 0x00E0:
                # 00E0 - CLS: Clear the display
                self.display = [0] * (DISPLAY_WIDTH * DISPLAY_HEIGHT)
                self.draw_flag = True
            elif opcode == 0x00EE:
                # 00EE - RET: Return from subroutine
                self.sp -= 1
                self.pc = self.stack[self.sp]

        elif first == 0x1000:
            # 1NNN - JP addr: Jump to address NNN
            self.pc = nnn

        elif first == 0x2000:
            # 2NNN - CALL addr: Call subroutine at NNN
            self.stack[self.sp] = self.pc
            self.sp += 1
            self.pc = nnn

        elif first == 0x3000:
            # 3XNN - SE Vx, byte: Skip next instruction if Vx == NN
            if self.V[x] == nn:
                self.pc += 2

        elif first == 0x4000:
            # 4XNN - SNE Vx, byte: Skip next instruction if Vx != NN
            if self.V[x] != nn:
                self.pc += 2

        elif first == 0x5000:
            # 5XY0 - SE Vx, Vy: Skip next instruction if Vx == Vy
            if self.V[x] == self.V[y]:
                self.pc += 2

        elif first == 0x6000:
            # 6XNN - LD Vx, byte: Set Vx = NN
            self.V[x] = nn

        elif first == 0x7000:
            # 7XNN - ADD Vx, byte: Set Vx = Vx + NN (no carry flag)
            self.V[x] = (self.V[x] + nn) & 0xFF

        elif first == 0x8000:
            self._execute_8xxx(opcode, x, y, n)

        elif first == 0x9000:
            # 9XY0 - SNE Vx, Vy: Skip next instruction if Vx != Vy
            if self.V[x] != self.V[y]:
                self.pc += 2

        elif first == 0xA000:
            # ANNN - LD I, addr: Set I = NNN
            self.I = nnn

        elif first == 0xB000:
            # BNNN - JP V0, addr (or BXNN with quirk)
            if self.quirks.jump:
                self.pc = (nnn & 0x0FF) + self.V[x]
            else:
                self.pc = nnn + self.V[0]

        elif first == 0xC000:
            # CXNN - RND Vx, byte: Set Vx = random(0-255) AND NN
            self.V[x] = random.randint(0, 255) & nn

        elif first == 0xD000:
            # DXYN - DRW Vx, Vy, N: Draw sprite at (Vx, Vy), height N
            self._draw_sprite(x, y, n)

        elif first == 0xE000:
            if nn == 0x9E:
                # EX9E - SKP Vx: Skip if key Vx is pressed
                if self.keypad[self.V[x] & 0x0F]:
                    self.pc += 2
            elif nn == 0xA1:
                # EXA1 - SKNP Vx: Skip if key Vx is NOT pressed
                if not self.keypad[self.V[x] & 0x0F]:
                    self.pc += 2

        elif first == 0xF000:
            self._execute_fxxx(opcode, x, nn)

    def _execute_8xxx(self, opcode, x, y, n):
        """Handle all 8XY_ ALU instructions."""
        if n == 0x0:
            # 8XY0 - LD Vx, Vy
            self.V[x] = self.V[y]

        elif n == 0x1:
            # 8XY1 - OR Vx, Vy
            self.V[x] |= self.V[y]
            self.V[0xF] = 0  # VF reset (quirk of original CHIP-8)

        elif n == 0x2:
            # 8XY2 - AND Vx, Vy
            self.V[x] &= self.V[y]
            self.V[0xF] = 0

        elif n == 0x3:
            # 8XY3 - XOR Vx, Vy
            self.V[x] ^= self.V[y]
            self.V[0xF] = 0

        elif n == 0x4:
            # 8XY4 - ADD Vx, Vy: VF = 1 if overflow
            result = self.V[x] + self.V[y]
            self.V[x] = result & 0xFF
            self.V[0xF] = 1 if result > 0xFF else 0

        elif n == 0x5:
            # 8XY5 - SUB Vx, Vy: VF = NOT borrow (1 if Vx >= Vy)
            flag = 1 if self.V[x] >= self.V[y] else 0
            self.V[x] = (self.V[x] - self.V[y]) & 0xFF
            self.V[0xF] = flag

        elif n == 0x6:
            # 8XY6 - SHR Vx {, Vy}: Shift right, VF = LSB before shift
            if self.quirks.shift:
                # CHIP-48: shift Vx in place
                flag = self.V[x] & 0x1
                self.V[x] = (self.V[x] >> 1) & 0xFF
            else:
                # Original: Vx = Vy >> 1
                flag = self.V[y] & 0x1
                self.V[x] = (self.V[y] >> 1) & 0xFF
            self.V[0xF] = flag

        elif n == 0x7:
            # 8XY7 - SUBN Vx, Vy: Vx = Vy - Vx, VF = NOT borrow
            flag = 1 if self.V[y] >= self.V[x] else 0
            self.V[x] = (self.V[y] - self.V[x]) & 0xFF
            self.V[0xF] = flag

        elif n == 0xE:
            # 8XYE - SHL Vx {, Vy}: Shift left, VF = MSB before shift
            if self.quirks.shift:
                flag = (self.V[x] >> 7) & 0x1
                self.V[x] = (self.V[x] << 1) & 0xFF
            else:
                flag = (self.V[y] >> 7) & 0x1
                self.V[x] = (self.V[y] << 1) & 0xFF
            self.V[0xF] = flag

    def _execute_fxxx(self, opcode, x, nn):
        """Handle all FX__ instructions."""
        if nn == 0x07:
            # FX07 - LD Vx, DT: Set Vx = delay timer
            self.V[x] = self.delay_timer

        elif nn == 0x0A:
            # FX0A - LD Vx, K: Wait for key press, store in Vx (blocking)
            self.waiting_for_key = True
            self.key_register = x

        elif nn == 0x15:
            # FX15 - LD DT, Vx: Set delay timer = Vx
            self.delay_timer = self.V[x]

        elif nn == 0x18:
            # FX18 - LD ST, Vx: Set sound timer = Vx
            self.sound_timer = self.V[x]

        elif nn == 0x1E:
            # FX1E - ADD I, Vx: I += Vx
            self.I = (self.I + self.V[x]) & 0xFFFF

        elif nn == 0x29:
            # FX29 - LD F, Vx: Set I to font sprite address for digit Vx
            self.I = FONT_START + (self.V[x] & 0x0F) * 5

        elif nn == 0x33:
            # FX33 - LD B, Vx: Store BCD of Vx at I, I+1, I+2
            value = self.V[x]
            self.memory[self.I] = value // 100
            self.memory[self.I + 1] = (value // 10) % 10
            self.memory[self.I + 2] = value % 10

        elif nn == 0x55:
            # FX55 - LD [I], Vx: Store V0..Vx into memory starting at I
            for i in range(x + 1):
                self.memory[self.I + i] = self.V[i]
            if not self.quirks.load_store:
                self.I += x + 1

        elif nn == 0x65:
            # FX65 - LD Vx, [I]: Load V0..Vx from memory starting at I
            for i in range(x + 1):
                self.V[i] = self.memory[self.I + i]
            if not self.quirks.load_store:
                self.I += x + 1

    def _draw_sprite(self, x_reg, y_reg, height):
        """DXYN: Draw an N-byte sprite at (Vx, Vy) using XOR. Set VF on collision."""
        x_pos = self.V[x_reg] % DISPLAY_WIDTH
        y_pos = self.V[y_reg] % DISPLAY_HEIGHT
        self.V[0xF] = 0

        for row in range(height):
            if y_pos + row >= DISPLAY_HEIGHT:
                break

            sprite_byte = self.memory[self.I + row]

            for col in range(8):
                if x_pos + col >= DISPLAY_WIDTH:
                    break

                if sprite_byte & (0x80 >> col):
                    pixel_index = (x_pos + col) + ((y_pos + row) * DISPLAY_WIDTH)

                    if self.display[pixel_index] == 1:
                        self.V[0xF] = 1  # Collision

                    self.display[pixel_index] ^= 1

        self.draw_flag = True

    def update_timers(self):
        """Decrement timers at 60 Hz. Returns True if sound should play."""
        if self.delay_timer > 0:
            self.delay_timer -= 1

        sound_active = False
        if self.sound_timer > 0:
            sound_active = True
            self.sound_timer -= 1

        return sound_active

    def key_pressed(self, key):
        """Handle a key press event. Resumes FX0A if waiting."""
        if 0 <= key <= 0xF:
            self.keypad[key] = True
            if self.waiting_for_key:
                self.V[self.key_register] = key
                self.waiting_for_key = False

    def key_released(self, key):
        """Handle a key release event."""
        if 0 <= key <= 0xF:
            self.keypad[key] = False
