# Techno:bit

[![Tests](https://github.com/mtg101/Techno-bit/actions/workflows/tests.yml/badge.svg)](https://github.com/mtg101/Techno-bit/actions/workflows/tests.yml)

Techno and chiptune on [BBC micro:bits](https://microbit.org/), for our coding club. Tracker music, like back in
the Amiga days, played by tiny computers.

There are two versions:

| | What it is | Where things stand |
|---|---|---|
| [**The band**](band/) | Up to 9 micro:bits play a tune together: each one plays a single track through its own speaker, and a conductor keeps them in time by radio. Written in MakeCode Blocks. Six tunes | Finished and tested on real boards. [Start here](band/README.md) to play it |
| [**Single**](single/) | One micro:bit plays a whole tune on its own, mixing 4 voices at once in MicroPython. Songs are written in [the tracker](tracker/), a web page | The player works on a real board: songs with their own instruments and most tracker effects; Korobeiniki plays whole. An OLED screen can show the song as it plays (optional). The tracker page is online: [open the tracker](https://mtg101.github.io/Techno-bit/tracker/) ([how to use it](tracker/README.md)). See [single/](single/README.md) |

## Demo (the band)

https://github.com/user-attachments/assets/debd2a19-0f8b-4f12-831e-922c98faf1f4

## Tests

[tests/](tests/README.md): programs that check the player, the tracker page, every song and the band still work
(`python tests/run_tests.py`). GitHub runs them after every push: the badge at the top says how the last run went.

## Behind the scenes

[CLAUDE.md](CLAUDE.md), [PLAN.md](PLAN.md) and [NOTES.md](NOTES.md): how I work on the project with Claude (an AI
assistant). Its instructions, what's next, and our running notes of what we decided and why. Not needed to play.
