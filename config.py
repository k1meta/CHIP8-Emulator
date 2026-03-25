# CHIP-8 Emulator Configuration

# Display
DISPLAY_WIDTH = 64
DISPLAY_HEIGHT = 32
SCALE = 10  # Each CHIP-8 pixel = 10x10 screen pixels -> 640x320 window

# Colors (R, G, B)
COLOR_OFF = (0, 0, 0)        # Background (black)
COLOR_ON = (255, 255, 255)   # Foreground (white)

# Timing
CPU_FREQ = 500    # Instructions per second (~500 Hz)
TIMER_FREQ = 60   # Timer decrement rate (60 Hz, fixed)
FPS = 60          # Display refresh rate

# Memory layout
MEMORY_SIZE = 4096
ROM_START = 0x200
FONT_START = 0x050
STACK_SIZE = 16
NUM_REGISTERS = 16
NUM_KEYS = 16

# Sound
BEEP_FREQUENCY = 440  # Hz (A4 note)
SAMPLE_RATE = 44100
BEEP_VOLUME = 0.3


# Quirks configuration (True = modern CHIP-48/SCHIP behavior, False = original CHIP-8)
class Quirks:
    def __init__(self):
        # 8XY6/8XYE: True = shift VX in place, False = copy VY to VX then shift
        self.shift = True
        # FX55/FX65: True = I unchanged after op, False = I incremented by X+1
        self.load_store = True
        # BNNN: True = jump to XNN + VX, False = jump to NNN + V0
        self.jump = False
