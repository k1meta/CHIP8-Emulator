import pygame


# CHIP-8 hex keypad (0x0-0xF) mapped to QWERTY keyboard
#
# Original COSMAC VIP:      QWERTY Mapping:
#   1 2 3 C                   1 2 3 4
#   4 5 6 D                   Q W E R
#   7 8 9 E                   A S D F
#   A 0 B F                   Z X C V

KEYMAP = {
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


class Keyboard:
    def __init__(self):
        self.quit_requested = False

    def process_events(self, cpu):
        """Process all Pygame events, updating key states on the CPU.

        Returns True if the emulator should continue running.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.quit_requested = True
                    return False

                if event.key in KEYMAP:
                    cpu.key_pressed(KEYMAP[event.key])

            elif event.type == pygame.KEYUP:
                if event.key in KEYMAP:
                    cpu.key_released(KEYMAP[event.key])

        return True
