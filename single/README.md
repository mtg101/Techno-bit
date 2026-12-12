# Techno:bit single

One BBC micro:bit V2 plays a whole tune on its own: a MicroPython program mixes several voices (bass, lead,
drums...) and plays them through the built-in speaker.

This is different from [the band](../band/), where each micro:bit plays one track. MakeCode can't mix several
sounds into one, so this version is written in MicroPython (for example in the editor at
[python.microbit.org](https://python.microbit.org/)).

**Where things stand:** the micro:bit can do it. Test 6 plays 4 voices (lead, bass, harmony and drums) cleanly,
with plenty of memory to spare. How a song is written down is agreed: see
[docs/song_format.md](docs/song_format.md). The first player that reads a song is in [player/](player/). Next:
effects, songs that define their own instruments (like tracker files), a real song, then a tracker web page for writing songs. The plan is in
[PLAN.md](../PLAN.md).

## The player

[player/main.py](player/main.py) is the player, and [player/song.py](player/song.py) is a song for it: the tune
from test 6, written in the [song format](docs/song_format.md). Both files go on the micro:bit. The player reads the
song, draws its sounds (about a second), then plays it with a ♪ on the LEDs. Like a tracker, it goes round the song
until you press **B**.

Version 1 plays notes, note-offs, instruments and the volume column; it reads effects but doesn't play them yet.

**Fitting the board:** the micro:bit has about 20 KB for all its files. The player with all its explanations
(16.5 KB) and a song (5 KB) is a bit more than that; without the comments, the player is 11.4 KB and fits. So
there are two copies:

- [player/main.py](player/main.py): the player with all its explanations. **Read this one.**
- [player/editor/](player/editor/): the same player without its comments, and the song, **for putting on a
  micro:bit** with the [micro:bit Python editor](https://python.microbit.org/): open `main.py`, then add `song.py`
  to the project, then **Send to micro:bit**. Every line is where it is in the explained player, so if an error
  names a line, look it up there.

The copy is made by [tools/make_editor_copy.py](tools/make_editor_copy.py): run it (from this folder) after
changing the player; `python tools/make_editor_copy.py --check` says whether the copy is up to date. (Our own
flash script, `C:\bin\microbit_flash.py main.py song.py`, takes the comments out by itself when files don't fit,
so from VS Code the explained player can be flashed as it is.)

## How it works, in short

- The speaker plays 7,812 samples (numbers from 0 to 255) a second, handed to it 32 at a time in an
  `AudioFrame`. 128 is silence.
- **A note** is a short loop of samples that holds a whole number of the note's cycles (A4: 71 samples hold 4
  cycles). The player reads 32 samples at a time from it and goes round and round, so a note can be held as long as
  you like.
- **A drum** is a "one-shot": its whole sound, drawn once (a kick's falling pitch, a snare's fading noise), played
  through once.
- **Mixing:** each frame, the voices' 32 samples are added together.
- **The song clock:** every note starts where it would be if it had been playing since the song began. Otherwise two
  voices playing the same note can start half a cycle apart and cancel each other out.

## The tests

Each test taught us something, so they're kept in order:

| Test | What it tries | What we found |
|---|---|---|
| [test_1_board.py](test_1_board.py) | No sound yet: which MicroPython is on the board, how much memory is free, what an `AudioFrame` can do, how fast mixing is | Adding frames is about 20 times faster than plain Python: fast enough for 4 voices |
| [test_2_two_voices.py](test_2_two_voices.py) | A lead and a bass playing Korobeiniki together | Steady, no gaps, but long notes click every step, like a drum |
| [test_3_held_notes.py](test_3_held_notes.py) | Held notes that jump back to a "loop point" | Works for some notes, not others (B4 is 18% out) |
| [test_4_phase_table.py](test_4_phase_table.py) | Each note drawn starting at many points in its cycle | A rough wobble you can hear |
| [test_5_exact_loops.py](test_5_exact_loops.py) | Exact loops and the song clock | Clean |
| [test_6_four_voices.py](test_6_four_voices.py) | 4 voices: lead, bass, harmony and drums | Clean, with 49 KB of memory to spare |

To run one: open [python.microbit.org](https://python.microbit.org/), load the file (**Open...**), plug in a
micro:bit V2 and **Send to micro:bit**, then **Show serial** to read what it prints. Tests 2-6 play through the
speaker; the LEDs show which part is playing.
