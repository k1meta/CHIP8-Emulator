# CHIP-8 Emulator

A fully functional **CHIP-8 emulator** written in Python using **Pygame** for display rendering, sound, and keyboard input. Built as a computer architecture project.

## What is CHIP-8?

CHIP-8 is an interpreted programming language developed in the mid-1970s for the COSMAC VIP and Tektronix 8-bit microcomputers. It features:

- **4 KB memory** (4096 bytes)
- **16 general-purpose 8-bit registers** (V0–VF)
- **64×32 monochrome display**
- **16-key hexadecimal keypad**
- **35 instructions** (2 bytes each)
- **Two timers** (delay and sound) decrementing at 60 Hz

## Project Structure

```
├── main.py          # Entry point — game loop, CLI argument parsing
├── cpu.py           # CPU core — registers, memory, all 35 opcodes
├── display.py       # Pygame rendering of the 64×32 display
├── sound.py         # Square wave beep via Pygame mixer
├── keyboard.py      # QWERTY-to-hex keypad mapping
├── config.py        # Constants (timing, display, quirks)
├── fontset.py       # Built-in 4×5 hex font sprites (80 bytes)
├── tests/
│   └── test_opcodes.py  # Unit tests for all opcodes
└── roms/            # Place CHIP-8 ROM files here (.ch8)
```

## Requirements

- Python 3.8+
- pygame-ce (or pygame)
- pytest (for running tests)
- numpy

```bash
pip install pygame-ce pytest numpy
```

## Usage

```bash
python main.py <rom_file>
```

### Examples

```bash
python main.py roms/ibm_logo.ch8
python main.py roms/pong.ch8 --speed 700
```

### Command-Line Options

| Flag | Description | Default |
|------|-------------|---------|
| `rom` | Path to CHIP-8 ROM file (.ch8) | Required |
| `--speed N` | CPU speed in Hz | 500 |
| `--original-shift` | Use original CHIP-8 shift behavior | Off (CHIP-48 mode) |
| `--original-loadstore` | Use original load/store (I incremented) | Off (modern mode) |
| `--chip48-jump` | Use CHIP-48 BNNN jump behavior | Off (original mode) |

## Keyboard Mapping

The CHIP-8 16-key hex keypad is mapped to your keyboard as follows:

```
CHIP-8 Keypad        Keyboard
┌───┬───┬───┬───┐   ┌───┬───┬───┬───┐
│ 1 │ 2 │ 3 │ C │   │ 1 │ 2 │ 3 │ 4 │
├───┼───┼───┼───┤   ├───┼───┼───┼───┤
│ 4 │ 5 │ 6 │ D │   │ Q │ W │ E │ R │
├───┼───┼───┼───┤   ├───┼───┼───┼───┤
│ 7 │ 8 │ 9 │ E │   │ A │ S │ D │ F │
├───┼───┼───┼───┤   ├───┼───┼───┼───┤
│ A │ 0 │ B │ F │   │ Z │ X │ C │ V │
└───┴───┴───┴───┘   └───┴───┴───┴───┘
```

Press **ESC** to quit.

## Architecture Overview

### Fetch-Decode-Execute Cycle

```
┌──────────┐    ┌──────────┐    ┌──────────┐
│  FETCH   │───>│  DECODE  │───>│ EXECUTE  │
│ 2 bytes  │    │ 4 nibbles│    │ opcode   │
│ at PC    │    │ + fields │    │ handler  │
└──────────┘    └──────────┘    └──────────┘
      ^                               │
      └───────────────────────────────┘
```

1. **Fetch**: Read 2 bytes from memory at PC (big-endian), increment PC by 2
2. **Decode**: Extract opcode fields (first nibble, NNN, NN, N, X, Y)
3. **Execute**: Dispatch to the appropriate instruction handler

### Memory Map

```
0x000 ┌─────────────────┐
      │  Reserved        │
0x050 ├─────────────────┤
      │  Font Sprites    │  (80 bytes, chars 0-F)
0x0A0 ├─────────────────┤
      │  (unused)        │
0x200 ├─────────────────┤
      │  Program/ROM     │  (loaded here)
      │                  │
      │                  │
0xFFF └─────────────────┘
```

### Implemented Opcodes (35 total)

| Category | Opcodes |
|----------|---------|
| Display | `00E0` (CLS), `DXYN` (DRW) |
| Flow | `1NNN` (JP), `2NNN` (CALL), `00EE` (RET), `BNNN` (JP V0) |
| Skip | `3XNN`, `4XNN`, `5XY0`, `9XY0`, `EX9E`, `EXA1` |
| Register | `6XNN` (LD), `7XNN` (ADD), `ANNN` (LD I), `CXNN` (RND) |
| ALU | `8XY0`–`8XY7`, `8XYE` (LD, OR, AND, XOR, ADD, SUB, SHR, SUBN, SHL) |
| Timer | `FX07`, `FX15`, `FX18` |
| Memory | `FX1E`, `FX29`, `FX33`, `FX55`, `FX65` |
| Input | `FX0A` (wait for key) |

### Quirks Configuration

Some CHIP-8 instructions have ambiguous behavior across implementations:

| Quirk | Original CHIP-8 | CHIP-48/SCHIP (Default) |
|-------|-----------------|------------------------|
| **Shift (8XY6/8XYE)** | Vx = Vy shifted | Vx shifted in place |
| **Load/Store (FX55/FX65)** | I incremented by X+1 | I unchanged |
| **Jump (BNNN)** | PC = NNN + V0 | PC = XNN + VX |

Use `--original-shift` and `--original-loadstore` flags to switch to original CHIP-8 behavior for ROMs that require it.

## Running Tests

```bash
python -m pytest tests/ -v
```

## Test ROMs

Place `.ch8` ROM files in the `roms/` directory. Recommended test ROMs:

- **IBM Logo** — Basic display test (draws the IBM logo)
- **test_opcode.ch8** (Corax89) — Tests all opcodes visually
- **BC_test.ch8** — Tests conditional jumps
- **Pong** — Classic game (tests input, display, timers)

These ROMs are widely available in public CHIP-8 ROM archives.
