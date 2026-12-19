# Techno:bit's tests

Programs that check the rest of the project still works: the player, the tracker page, every song and the band.
They run on a laptop in a few minutes, and on GitHub after every push (the badge on the
[front page](../README.md) says how the last run went).

## Running them

From the project's top folder (Python 3 and Node.js; Chrome for the page tests; nothing to install):

```
python tests/run_tests.py              every test (about 4 minutes)
python tests/run_tests.py --quick      only the quick ones (a few seconds)
python tests/run_tests.py page         only the tests whose name has "page" in it
```

Each test prints **PASS** or **FAIL**; a failure shows the last lines it printed, saying what went wrong.

## What they check

| Test | What it checks |
|---|---|
| **songs** ([check_songs.py](check_songs.py)) | Every example song and every import (the band's tunes, the CityXen `.mod`s): Python and the page compile it to the same `song.bin`, it fits on the micro:bit, and the player makes exactly the sound saved in [songs_sound.json](songs_sound.json) |
| **song errors** ([check_song_errors.py](check_song_errors.py)) | 27 songs with one mistake each: both compilers give the right message, on the right line |
| **editor copy** | The shortened copies of the player (for python.microbit.org and the page) are up to date ([make_editor_copy.py](../single/tools/make_editor_copy.py) `--check`) |
| **import** | The page's `.mod` / `.xm` import ([check_import.py](../single/tools/check_import.py)) |
| **tracker** | The page's sound and `song.bin` are exactly the player's and the compiler's ([check_tracker.py](../single/tools/check_tracker.py)) |
| **oled**, **strip** | The pretend OLED screen and LED strip on the page show what the board shows ([check_oled.py](../single/tools/check_oled.py), [check_strip.py](../single/tools/check_strip.py)) |
| **band** ([check_band.py](check_band.py)) | The band's 6 tunes: no problems, each program still made from its `.xm`, and a pretend micro:bit plays what the `.xm` says |
| **page** ([page_tests.js](page_tests.js)) | The tracker page itself, in a hidden Chrome with the sound off: it loads, the examples play, typing notes, undo, the number boxes, save and open, Share, Download .hex, the OLED and strip settings, the phone layout, and the Beat maker (clicks write the right notes, drums and `===`; a track it can't show is left alone; a new scale moves the notes) |
| **tour** | **▶ Show me** runs to the end and gives your song back, in the Tracker and in the Beat maker (where it checks the song it made) (4 minutes) |

If a page test fails, a screenshot of the page is saved in `tests/failures/`. On GitHub they're under the run's
**Artifacts**.

## When a sound changes on purpose

**songs** saves a fingerprint of every song's sound. After changing the player's sound on purpose (or a song),
it will fail, saying which songs sound different. Listen to them, and if they're right, save the new sound:

```
python tests/run_tests.py --update
```

## What they can't check

The real micro:bit: its timing, the sound out of the speaker, the OLED screen and the LED strip, and **Send to
micro:bit** over USB. Those still need a person and a board.
