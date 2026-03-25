import pygame

from config import DISPLAY_WIDTH, DISPLAY_HEIGHT, SCALE, COLOR_ON, COLOR_OFF


class Display:
    def __init__(self):
        self.width = DISPLAY_WIDTH * SCALE
        self.height = DISPLAY_HEIGHT * SCALE
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("CHIP-8 Emulator")

    def render(self, display_buffer):
        """Draw the 64x32 CHIP-8 display buffer scaled up to the window."""
        self.screen.fill(COLOR_OFF)

        for y in range(DISPLAY_HEIGHT):
            for x in range(DISPLAY_WIDTH):
                if display_buffer[x + y * DISPLAY_WIDTH]:
                    rect = pygame.Rect(x * SCALE, y * SCALE, SCALE, SCALE)
                    pygame.draw.rect(self.screen, COLOR_ON, rect)

        pygame.display.flip()

    def clear(self):
        """Clear the screen to background color."""
        self.screen.fill(COLOR_OFF)
        pygame.display.flip()
