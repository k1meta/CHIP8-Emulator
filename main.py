import sys
import argparse

import pygame

from cpu import Chip8
from display import Display
from sound import Sound
from keyboard import Keyboard
from config import CPU_FREQ, FPS, Quirks


def parse_args():
    parser = argparse.ArgumentParser(description="CHIP-8 Emulator")
    parser.add_argument("rom", help="Path to a CHIP-8 ROM file (.ch8)")
    parser.add_argument(
        "--speed", type=int, default=CPU_FREQ,
        help=f"CPU speed in Hz (default: {CPU_FREQ})",
    )
    parser.add_argument(
        "--original-shift", action="store_true",
        help="Use original CHIP-8 shift behavior (copy Vy then shift)",
    )
    parser.add_argument(
        "--original-loadstore", action="store_true",
        help="Use original CHIP-8 load/store behavior (I incremented)",
    )
    parser.add_argument(
        "--chip48-jump", action="store_true",
        help="Use CHIP-48 jump behavior (BXNN: PC = XNN + VX)",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    # Configure quirks
    quirks = Quirks()
    if args.original_shift:
        quirks.shift = False
    if args.original_loadstore:
        quirks.load_store = False
    if args.chip48_jump:
        quirks.jump = True

    # Initialize CPU and load ROM
    cpu = Chip8(quirks)
    try:
        cpu.load_rom(args.rom)
    except FileNotFoundError:
        print(f"Error: ROM file '{args.rom}' not found.")
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    # Initialize Pygame subsystems
    pygame.init()
    display = Display()
    sound = Sound()
    keyboard = Keyboard()
    clock = pygame.time.Clock()

    # How many CPU cycles to run per frame
    cycles_per_frame = max(1, args.speed // FPS)

    running = True
    while running:
        # Process input
        running = keyboard.process_events(cpu)

        # Execute CPU cycles for this frame
        for _ in range(cycles_per_frame):
            cpu.cycle()

        # Update timers once per frame (60 Hz)
        sound_active = cpu.update_timers()

        # Sound control
        if sound_active:
            sound.start()
        else:
            sound.stop()

        # Render display if it changed
        if cpu.draw_flag:
            display.render(cpu.display)
            cpu.draw_flag = False

        # Cap at 60 FPS
        clock.tick(FPS)

    # Cleanup
    sound.stop()
    pygame.quit()


if __name__ == "__main__":
    main()
