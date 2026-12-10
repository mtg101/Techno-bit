# Techno:bit tools

Python tools for making a tune: from an `.xm` file in a tracker to a program for the micro:bits.
Plain Python 3, nothing to install. Run them from the `band` folder (the one with `mods/` and `programs/`
in it): `cd band` first.

| Tool | What it does |
|---|---|
| `check_tune.py` | Checks an `.xm` against the Techno:bit rules: problems that stop it playing, and warnings worth a listen |
| `xm_to_program.py` | Turns an `.xm` into the tune's MakeCode Python program |
| `mock_microbit.py` | Runs a program on a pretend micro:bit and checks it plays exactly what its `.xm` says |
| `xm.py` | The shared toolkit: reads and writes `.xm` files (the other tools use it; so can your own scripts) |

## Making a new tune

1. **Write the tune** in a tracker such as [OpenMPT](https://openmpt.org/). Start from a copy of any tune in
   `mods/`: it already has the right speed, tempo, 32-row patterns, 8 channels and instruments. The rules are in
   [the tracker format](../docs/tracker_format.md).
2. **Check it:**
   ```
   python tools/check_tune.py mods/my_tune.xm
   ```
   Fix any **problems**. **Warnings** (two notes a semitone apart, the same drum twice on one row, the same note
   twice in a row on one board) are worth a listen, but some tunes keep a few on purpose.
3. **Make its program:**
   ```
   python tools/xm_to_program.py mods/my_tune.xm
   ```
   It writes `programs/my_tune.py` (use `--out` to put it somewhere else). It copies the tracker code from
   `programs/korobeiniki.py` and puts your tune in. If your tune uses a sound only one program has (Manic
   Miner's noise), use that program as the base: `--base programs/manic_miner.py`.
4. **Test it on a pretend micro:bit:**
   ```
   python tools/mock_microbit.py programs/my_tune.py mods/my_tune.xm
   ```
5. **Into MakeCode:** start a new project, switch to Python, paste in `programs/my_tune.py`, switch to Blocks, download the
   hex and flash every micro:bit. Then try it on the real boards: the pretend micro:bit doesn't test the radio
   or the buttons, and it can't tell you how it sounds.

On Windows you can use backslashes: `python tools\check_tune.py mods\my_tune.xm`.

## Writing a tune with code

`xm.py` can write `.xm` files too, so a tune can be made by a script instead of by hand:

```python
from xm import write_xm, empty_pattern, note_number

p = empty_pattern()                          # 32 rows x 8 channels of empty cells
p[0][0] = (note_number("D-5"), 1)            # row 0, track 1: the note D-5 on instrument 1 (a tone)
p[0][3] = (note_number("C-4"), 2)            # row 0, track 4: a kick (instrument 2)
p[4][0] = (97, 0)                            # row 4, track 1: note-off (silence)
write_xm("mods/my_tune.xm", [p], order=[0, 0], template="mods/korobeiniki.xm", title="My tune")
```

The instruments (what you hear in OpenMPT) are copied from the `template` tune.
