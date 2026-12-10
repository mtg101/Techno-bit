# Techno:bit single

One BBC micro:bit V2 plays a whole tune on its own: a MicroPython program mixes several voices (bass, lead,
drums...) and plays them through the built-in speaker.

This is different from [the band](../band/), where each micro:bit plays one track. MakeCode can't mix several
sounds into one, so this version is written in MicroPython (for example in the editor at
[python.microbit.org](https://python.microbit.org/)).

**Where things stand:** just starting. The first step is a small test program on a real board, to find out whether
the micro:bit can mix 4 voices fast enough and with enough memory to spare. The plan is in [PLAN.md](../PLAN.md).

## The tests

| Test | What it finds out |
|---|---|
| [test_1_board.py](test_1_board.py) | No sound yet: which MicroPython is on the board, how much memory is free, what an `AudioFrame` (a list of sound samples) can do, and how fast plain Python can mix 4 voices |

To run one: open [python.microbit.org](https://python.microbit.org/), load the file (**Open...**), plug in a
micro:bit V2 and **Send to micro:bit**, then **Show serial** to read what it prints. It also scrolls a short summary
across the LEDs.
