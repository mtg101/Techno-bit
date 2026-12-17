"""Check that the tracker page (tracker/) still matches the player and the compiler, exactly.

The page has JavaScript copies of two Python programs, so it can compile and play songs in the browser:
    tracker/song.js    a copy of tools/compile_song.py
    tracker/player.js  a copy of player/main.py's sound (its loops, mixing, ticks and effects)
After changing either Python program, change its copy the same way, then run this. It checks, for every song in
player/ and songs/ and a test song of its own that uses every effect and every kind of wave:
    1. song.js compiles the same song.bin as compile_song.py, byte for byte, and the song.py it writes compiles to
       the same bytes again;
    2. share.js (Share: the song in a link) gives back exactly the same song from its link;
    3. player.js makes the same sound as the player, sample for sample. The player runs here on the PC with
       pretend micro:bit modules (as our other PC checks do). Noise uses a different random number generator in
       the browser, so for this check each noise instrument is swapped for a triangle wave, in both.

Usage (from the single/ folder; needs Node.js, https://nodejs.org, for the JavaScript):
    python tools/check_tracker.py
"""

import glob
import json
import os
import subprocess
import sys
import tempfile
import types

sys.dont_write_bytecode = True  # no __pycache__ folder from importing the compiler
import compile_song  # noqa: E402 (after the line above, on purpose)

HERE = os.path.dirname(os.path.abspath(__file__))
SINGLE = os.path.join(HERE, "..")
TRACKER = os.path.join(SINGLE, "..", "tracker")

# A song that uses every wave, every envelope (with loops), the volume column, === and every effect the player
# plays: 0 arpeggio, A volume slide (and A00), B jump, C volume, D break, ECx cut, EDx delay, F speed and bpm.
TEST_SONG = '''SONG = """
TECHNOBIT SONG 2
title Every effect
bpm 125
speed 6
instrument 01 square
  wave square 50
instrument 02 thin
  wave square 25
  duty 50 | 25 12
instrument 03 triangle
  wave triangle
  volume | 64 32
instrument 04 saw
  wave saw
  pitch | 0 12
instrument 05 drawn
  wave 0 4 8 12 15 12 8 4
  volume 64 60 56 52 48
instrument 06 noise
  wave noise
  volume 56 39 25 14 6 2 0
order 00 01 02
pattern 00 rows=16
{p0}
pattern 01 rows=8
{p1}
pattern 02 rows=4
{p2}
"""
'''

EMPTY = "... .. ... ..."


def rows(count, cells):
    """Pattern rows as text: cells is {row: [4 cells]}; other rows are empty."""
    return "\n".join("{:02d}  {}".format(r, "  ".join(cells.get(r, [EMPTY] * 4))) for r in range(count))


def test_song():
    p0 = rows(16, {
        0: ["C-4 01 ... 047", "E-3 03 ... ...", "G-4 04 v32 ...", "C-4 06 ... ..."],
        2: ["... .. ... A04", EMPTY, "... .. ... C20", "C-4 06 ... EC2"],
        4: ["D-4 02 ... ...", "=== .. ... ...", "A-4 05 ... ED3", EMPTY],
        6: ["... .. ... A20", "G-3 03 ... ...", EMPTY, "C-2 06 ... ..."],
        8: ["E-4 01 v40 A00", EMPTY, EMPTY, "C-5 06 ... ..."],
        10: ["=== .. ... ...", EMPTY, "B-4 04 ... 037", EMPTY],
        12: [EMPTY, "A-2 03 ... F04", EMPTY, "C-4 06 ... ..."],
        13: [EMPTY, EMPTY, EMPTY, "C-4 06 ... ED9"],
        14: ["G-4 02 ... F90", EMPTY, EMPTY, "... .. ... D04"],
    })
    p1 = rows(8, {
        0: ["C-5 05 ... 0C0", EMPTY, EMPTY, EMPTY],
        4: [EMPTY, "C-3 03 v20 ...", EMPTY, "C-4 06 ... ..."],
        6: ["... .. ... A00", EMPTY, EMPTY, "... .. ... B02"],
    })
    p2 = rows(4, {0: ["C-4 01 ... ...", "E-4 02 ... ...", "G-4 03 ... ...", "C-5 04 ... ..."]})
    return TEST_SONG.format(p0=p0, p1=p1, p2=p2)


SONG_JS = """
const Song = require(process.argv[1]);
const fs = require("fs");
const s = Song.readText(fs.readFileSync(process.argv[2], "utf8"));
fs.writeFileSync(process.argv[3], Song.pack(s));
fs.writeFileSync(process.argv[4], Song.writeText(s));
"""

LINK_JS = """
global.Song = require(process.argv[1]);
const Share = require(process.argv[2]), fs = require("fs");
const s = Song.readText(fs.readFileSync(process.argv[3], "utf8"));
Share.pack(s).then(Share.unpack).then(back => {
    fs.writeFileSync(process.argv[4], Song.writeText(back) === Song.writeText(s) ? "same" : "DIFFERENT");
}, e => fs.writeFileSync(process.argv[4], "BROKEN: " + e.message));
"""

PLAYER_JS = """
const Song = require(process.argv[1]), Player = require(process.argv[2]), fs = require("fs");
fs.writeFileSync(process.argv[4], Player.render(Song.readText(fs.readFileSync(process.argv[3], "utf8"))).samples);
"""


def node(script, *args):
    subprocess.run(["node", "-e", script] + [os.path.abspath(a) for a in args], check=True)


def pretend_modules(played):
    """The micro:bit modules the player imports, pretend ones that work on the PC. Every frame the player
    hands audio.play is kept in played."""
    class AudioFrame:
        def __init__(self):
            self.d = bytearray([128] * 32)

        def copyfrom(self, source):
            self.d[:] = bytes(source)[:32]

        def __getitem__(self, i):  # a sample (oled.py's scope reads them)
            return self.d[i]

        def __iadd__(self, other):  # adding frames: each sample, kept within 0-255
            for i in range(32):
                self.d[i] = max(0, min(255, self.d[i] + other.d[i] - 128))
            return self

        def __imul__(self, f):      # scaling a frame: each sample moves towards 128
            for i in range(32):
                self.d[i] = max(0, min(255, int(128 + (self.d[i] - 128) * f)))
            return self

    def play(frames, wait=True):
        for frame in frames:
            played.extend(frame.d)

    audio = types.ModuleType("audio")
    audio.AudioFrame = AudioFrame
    audio.play = play
    audio.is_playing = lambda: False   # play() above has played every frame already
    microbit = types.ModuleType("microbit")
    microbit.display = types.SimpleNamespace(show=lambda *a: None, clear=lambda: None)
    microbit.button_a = types.SimpleNamespace(was_pressed=lambda: False)
    microbit.button_b = types.SimpleNamespace(was_pressed=lambda: False)

    class Image:
        MUSIC_QUAVER = None
        SQUARE = None

        def __init__(self, picture):
            pass

    microbit.Image = Image
    gc = types.ModuleType("gc")
    gc.collect = lambda: None
    gc.mem_free = lambda: 50000
    return {"audio": audio, "microbit": microbit, "gc": gc}


class SongOver(Exception):
    """The song has played once round and the player is waiting for a button: the run is over."""


def stop_waiting(ms):
    raise SongOver


def run_player(folder, source=None):
    """Run player/main.py (or the player given as source) on the PC once round the song in folder/song.bin:
    every sample it plays."""
    import re
    import time
    if source is None:
        with open(os.path.join(SINGLE, "player", "main.py"), encoding="utf-8") as f:
            source = f.read()
    source, found = re.subn(r"^LOOPS ?= ?0\b", "LOOPS = 1", source, flags=re.M)
    assert found == 1, "the player's LOOPS line has changed"
    played = []
    saved = {name: sys.modules.get(name) for name in ("audio", "microbit", "gc")}
    sys.modules.update(pretend_modules(played))
    for name in ("ticks_us", "ticks_ms", "ticks_diff"):
        if not hasattr(time, name):
            setattr(time, name, {"ticks_us": lambda: int(time.perf_counter() * 1e6),
                                 "ticks_ms": lambda: int(time.perf_counter() * 1e3),
                                 "ticks_diff": lambda a, b: a - b}[name])
    sleep_ms = getattr(time, "sleep_ms", None)
    time.sleep_ms = stop_waiting   # after the song, the player waits for A or B: that's the end of the run
    here = os.getcwd()
    os.chdir(folder)
    try:
        exec(compile(source, "main.py", "exec"), {"__name__": "__main__", "print": lambda *a, **k: None})
    except SongOver:
        pass
    finally:
        if sleep_ms is None:
            del time.sleep_ms
        else:
            time.sleep_ms = sleep_ms
        os.chdir(here)
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    return bytes(played)


def main():
    songs = [os.path.join(SINGLE, "player", "song.py")] + sorted(glob.glob(os.path.join(SINGLE, "songs", "*.py")))
    song_js = os.path.join(TRACKER, "song.js")
    player_js = os.path.join(TRACKER, "player.js")
    problems = 0
    with open(os.path.join(TRACKER, "board_player.js"), encoding="utf-8") as f:
        js = f.read()
    short_player = json.loads(js[js.index("const BOARD_PLAYER = ") + len("const BOARD_PLAYER = "):js.rindex(";")])
    with tempfile.TemporaryDirectory() as work:
        test = os.path.join(work, "every_effect.py")
        with open(test, "w", encoding="utf-8") as f:
            f.write(test_song())
        for n, path in enumerate(songs + [test]):
            name = os.path.basename(path)
            folder = os.path.join(work, str(n))
            os.makedirs(folder)
            # 1. The compiler: the same bytes, and the text it writes compiles to them again.
            expected = compile_song.pack(compile_song.read_text(path))
            js_bin, js_text = os.path.join(folder, "js.bin"), os.path.join(folder, "js.py")
            node(SONG_JS, song_js, path, js_bin, js_text)
            with open(js_bin, "rb") as f:
                same_bin = f.read() == expected
            same_text = compile_song.pack(compile_song.read_text(js_text)) == expected
            link_out = os.path.join(folder, "link.txt")
            node(LINK_JS, song_js, os.path.join(TRACKER, "share.js"), path, link_out)
            with open(link_out, encoding="utf-8") as f:
                link = f.read()
            # 2. The player: the same samples (noise swapped for a triangle, in both).
            with open(path, encoding="utf-8") as f:
                text = f.read().replace("wave noise", "wave triangle")
            quiet = os.path.join(folder, "song.py")
            with open(quiet, "w", encoding="utf-8") as f:
                f.write(text)
            with open(os.path.join(folder, "song.bin"), "wb") as f:
                f.write(compile_song.pack(compile_song.read_text(quiet)))
            board = run_player(folder)
            same_short = run_player(folder, short_player) == board  # the shortened copy the page uses
            js_raw = os.path.join(folder, "js.raw")
            node(PLAYER_JS, song_js, player_js, quiet, js_raw)
            with open(js_raw, "rb") as f:
                page = f.read()
            same_sound = page == board
            ok = same_bin and same_text and same_sound and same_short and link == "same"
            problems += not ok
            print("{:<20} song.bin {}, saved text {}, link {}, sound {} ({:,} samples), shortened player {}".format(
                name, "same" if same_bin else "DIFFERENT", "same" if same_text else "DIFFERENT", link,
                "same" if same_sound else "DIFFERENT", len(board), "same" if same_short else "DIFFERENT"))
    if problems:
        print("The tracker doesn't match: change tracker/song.js, share.js or player.js to match.")
        return 1
    print("The tracker matches the compiler and the player.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
