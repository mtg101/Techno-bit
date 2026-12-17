"""Turn one of the band's tunes (an .xm in band/mods/) into a song for the single-board player.

The band's tracks 1-4 make the whole tune (tracks 5-8 are extras), so they become the 4 voices. The band's
sounds become instruments written in the song, copied from the band's MakeCode sounds (a wave, a start and end
pitch, a start and end volume, a length), one number a tick. They keep the band's instrument numbers, so the
cells copy straight across. The result is an ordinary song.py: change its instruments as you like, then compile
it with compile_song.py.

Usage (from the single/ folder):
    python tools/band_to_song.py korobeiniki                  band/mods/korobeiniki.xm -> songs/korobeiniki.py

Plain Python 3, nothing to install.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BAND = os.path.join(HERE, "..", "..", "band")
sys.path.insert(0, os.path.join(BAND, "tools"))
sys.dont_write_bytecode = True  # no __pycache__ folder in the band's tools
from xm import read_xm, note_name, NOTE_OFF  # noqa: E402 (needs the line above)

VOICES = 4

# The band's sounds as instruments. Ticks are 1/12 of a 200 ms row (the band's speed 12, tempo 150): 17 ms.
# MakeCode's volumes (0-255) are a quarter here (0-64). Notes in comments: what the band plays them on.
BAND_KIT = """\
instrument 01 tone
  wave square 50
instrument 02 kick
  # MakeCode: sine 520 -> 170 Hz, 100 ms, fading. Triangle is our nearest to a sine. On C-4: +12 down to -7.
  wave triangle
  volume 64 53 43 32 21 11 0
  pitch 12 8 4 1 -3 -7
instrument 03 snare
  # noise, 140 ms, fading
  wave noise
  volume 52 46 40 33 27 21 14 8 2 0
instrument 04 clap
  # noise with a tremolo, 100 ms
  wave noise
  volume 48 20 40 16 28 8 0
instrument 05 hat
  # noise, 40 ms
  wave noise
  volume 28 16 4 0
instrument 06 openhat
  # noise, 250 ms
  wave noise
  volume 30 28 26 24 22 20 18 16 14 12 10 8 6 4 2 0
instrument 07 crash
  # noise, 800 ms
  wave noise
  volume {crash}
instrument 08 tom
  # sine 420 -> 240 Hz on C-4 (low), 630 -> 360 Hz on G-4 (high): the same shape, +8 down to -1
  wave triangle
  volume 60 53 47 40 33 27 20 13 7 0
  pitch 8 7 6 5 4 3 2 1 0 -1
instrument 09 pew
  # square 1500 -> 350 Hz on C-4 (low), 3000 -> 700 Hz on C-5 (high): +30 down to +5
  wave square 50
  volume 50 43 36 29 21 14 7 0
  pitch 30 26 22 18 13 9 5
instrument 10 hoover
  # saw 555 -> 330 Hz on E-4, 740 -> 440 Hz on A-4: +9 down to 0, 200 ms
  wave saw
  volume 57 54 52 49 46 44 41 38 35 33 30 27 0
  pitch 9 8 7 6 5 4 3 2 1 0
""".format(crash=" ".join(str(42 - 42 * t // 48) for t in range(49)))

# Manic Miner's tape-loading noise: noise at full volume for a second, played on C-4, G-4 or C-5 (low, middle,
# high screech). Our noise is plain hiss on C-4 and above, so all three would sound the same: two octaves down
# (C-2, G-2, C-3) each holds its samples a different time (4, 3, 2), rougher to smoother. Only in songs that use it.
TAPE_NOISE = """\
instrument 11 tape
  # noise 1000 / 1600 / 2000 Hz with a warble, 1 s, on C-4 / G-4 / C-5
  wave noise
  volume 40
  pitch -24
"""


def cell_text(cell):
    """An .xm cell (note, instrument, ...) -> our cell: note, instrument, volume, effect."""
    note, inst = cell[0], cell[1]
    if note == NOTE_OFF:
        text = "==="
    elif note:
        text = note_name(note)
    else:
        text = "..."
    return "{} {} ... ...".format(text, "{:02d}".format(inst) if inst and note != NOTE_OFF else "..")


def convert(name):
    tune = read_xm(os.path.join(BAND, "mods", name + ".xm"))
    title = name.replace("_", " ").title()  # "manic_miner" -> "Manic Miner"
    lines = ["# A Techno:bit song: {}, tracks 1-4 of the band's version (band/mods/{}.xm), made by".format(title, name),
             "# tools/band_to_song.py. The instruments copy the band's MakeCode sounds. Compile it into song.bin",
             "# (from the single/ folder): python tools/compile_song.py songs/{}.py".format(name),
             'SONG = """',
             "TECHNOBIT SONG 2",
             "title " + title,
             "message Tracks 1-4 of the band's " + name + ".xm.",
             "bpm {}".format(tune["tempo"]),
             "speed {}".format(tune["speed"]),
             ""]
    lines += BAND_KIT.rstrip("\n").split("\n")
    if any(row[v][1] == 11 for pattern in tune["patterns"] for row in pattern for v in range(VOICES)):
        lines += TAPE_NOISE.rstrip("\n").split("\n")
    lines += ["", "order " + " ".join("{:02d}".format(p) for p in tune["order"]), "restart 00"]
    for number, pattern in enumerate(tune["patterns"]):
        lines += ["", "pattern {:02d} rows={}".format(number, len(pattern))]
        for r, row in enumerate(pattern):
            cells = []
            for v in range(VOICES):
                text = cell_text(row[v])
                # The band stops all sound at the end of each pattern: a voice with nothing on row 0 stops.
                if r == 0 and text.startswith("..."):
                    text = "=== .. ... ..."
                cells.append(text)
            lines.append("{:02d}  {}".format(r, "  ".join(cells)))
    lines.append('"""')
    return "\n".join(lines) + "\n"


def main(args):
    if len(args) != 1:
        print(__doc__)
        return 1
    name = args[0]
    out_dir = os.path.join(HERE, "..", "songs")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, name + ".py")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(convert(name))
    print("band/mods/{}.xm -> songs/{}.py ({:,} bytes)".format(name, name, os.path.getsize(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
