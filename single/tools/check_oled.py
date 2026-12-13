"""Check that the tracker page's pretend OLED screen draws exactly what player/oled.py draws on the board.

The page has JavaScript copies (tracker/oled.js: the drawing; tracker/player.js: each voice's bar height), and the
board gets shortened copies of oled.py with only the effects picked (tracker/board_oled.js). After changing
oled.py, change oled.js the same way, run tools/make_editor_copy.py, then run this. For every song in player/ and
songs/ it checks:
    1. the bars' heights: player.js records the same height for each voice, every frame, as oled.py works out
       from the player's voice_note and voice_level (the player runs here with pretend micro:bit modules);
    2. the pictures: oled.js draws the same dots as oled.py, page for page: the tracker view at every row of the
       song, the bars, the logo switching between them, and the beat flash's brightness;
    3. the board's copies: each of the six shortened copies puts the same dots on a pretend screen as the full
       oled.py (both run as on the board, step by step, through the same few moments of the song).

Usage (from the single/ folder; needs Node.js, https://nodejs.org, for the JavaScript):
    python tools/check_oled.py
"""

import base64
import builtins
import glob
import json
import os
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
import check_tracker  # noqa: E402 (the pretend player run, and the tracker's paths)
import compile_song  # noqa: E402

SINGLE, TRACKER = check_tracker.SINGLE, check_tracker.TRACKER

# The JavaScript side: the heights player.js records, and oled.js's pictures for the same moments.
OLED_JS = """
const [songJs, playerJs, oledJs, songPy, movesJson, out] = process.argv.slice(1);
const Song = require(songJs), Player = require(playerJs), Oled = require(oledJs), fs = require("fs");
const song = Song.readText(fs.readFileSync(songPy, "utf8"));
const moves = JSON.parse(fs.readFileSync(movesJson, "utf8"));
const pictures = [];
const screen = Oled.make(song, ["tracker", "bars"], 4);
const keep = () => screen.pages.forEach(p => pictures.push(...p));
keep();
for (const [position, number, row] of moves.rows) { screen.place(position, number); screen.tracker(number, row); keep(); }
screen.next(); keep();
for (const h of moves.heights) { screen.bars(h); keep(); }
screen.next(); keep();
const bright = [];
for (const [position, number, row] of moves.rows) {
    const cell = song.patterns[number][row][3];
    screen.beat(cell ? cell[0] : 0); bright.push(screen.bright);
    for (let k = 0; k < 3; k++) { screen.fade(); bright.push(screen.bright); }
}
fs.writeFileSync(out, JSON.stringify({heights: Array.from(Player.render(song).heights),
                                      pictures: Buffer.from(pictures).toString("base64"), bright}));
"""


class PretendScreen:
    """An SSD1306 on the PC: follows the commands and dots oled.py sends, into its own memory."""
    def __init__(self):
        self.ram = bytearray(1024)
        self.c0, self.c1, self.p0, self.p1, self.c, self.p = 0, 127, 0, 7, 0, 0

    def write(self, address, buffer):
        buffer = bytes(buffer)
        if buffer[0] == 0x00:   # commands
            cmds, i = buffer[1:], 0
            while i < len(cmds):
                c = cmds[i]
                if c == 0x21:
                    self.c0, self.c1, self.c = cmds[i + 1], cmds[i + 2], cmds[i + 1]
                    i += 3
                elif c == 0x22:
                    self.p0, self.p1, self.p = cmds[i + 1], cmds[i + 2], cmds[i + 1]
                    i += 3
                elif c in (0x81, 0xD5, 0xA8, 0xD3, 0x8D, 0x20, 0xDA, 0xD9, 0xDB):
                    i += 2
                else:
                    i += 1
        else:                   # 0x40: dots
            for b in buffer[1:]:
                self.ram[self.p * 128 + self.c] = b
                self.c += 1
                if self.c > self.c1:
                    self.c, self.p = self.c0, self.p + 1
                    if self.p > self.p1:
                        self.p = self.p0


def load_oled(source, screen, touch, clock):
    """oled.py (or a copy of it) as a module, with pretend micro:bit parts and a pretend clock."""
    microbit = types.ModuleType("microbit")
    microbit.i2c = types.SimpleNamespace(init=lambda **k: None, scan=lambda: [0x3C], write=screen.write)
    microbit.pin19 = microbit.pin20 = None
    microbit.pin_logo = types.SimpleNamespace(is_touched=lambda: touch[0])
    saved = sys.modules.get("microbit")
    sys.modules["microbit"] = microbit
    module = types.ModuleType("oled")
    try:
        exec(compile(source, "oled.py", "exec"), module.__dict__)
    finally:
        sys.modules["microbit"] = saved
        if saved is None:
            del sys.modules["microbit"]
    module.time = types.SimpleNamespace(ticks_ms=lambda: clock[0], ticks_diff=lambda a, b: a - b,
                                        sleep_ms=lambda ms: None)
    return module


def read_song(folder):
    """The song as main.py reads it (song, patterns, song_data): main.py's own reader, up to its playing part."""
    with open(os.path.join(SINGLE, "player", "main.py"), encoding="utf-8") as f:
        source = f.read()
    source = source[:source.index("# --- Playing ---")]
    modules = check_tracker.pretend_modules([])
    saved = {name: sys.modules.get(name) for name in modules}
    sys.modules.update(modules)
    sys.modules["oled"] = None   # no screen while reading: "import oled" fails, as with no oled.py
    here = os.getcwd()
    os.chdir(folder)
    try:
        g = {"__name__": "reader", "print": lambda *a, **k: None}
        exec(compile(source, "main.py", "exec"), g)
        g["read_song"]("song.bin")
    finally:
        os.chdir(here)
        del sys.modules["oled"]
        for name, module in saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module
    return g["song"], g["patterns"], g["song_data"]


def board_heights(folder):
    """The player run once round the song: each voice's bar height every frame, worked out as oled.py's
    draw_bars does from voice_note and voice_level."""
    note, level, heights = [0] * 4, [0.0] * 4, []

    class Frames(list):
        def extend(self, samples):   # the pretend speaker takes a frame: note the heights at that moment
            for v in range(4):
                heights.append(min(48, int(level[v] * 48)) if note[v] else 0)

    with open(os.path.join(SINGLE, "player", "main.py"), encoding="utf-8") as f:
        source = f.read()
    for old, new in (("voice_note = [0] * VOICES", "voice_note = OLED_NOTE"),
                     ("voice_level = [0.0] * VOICES", "voice_level = OLED_LEVEL")):
        assert source.count(old) == 1, "main.py's line has changed: " + old
        source = source.replace(old, new)
    builtins.OLED_NOTE, builtins.OLED_LEVEL = note, level
    real = check_tracker.pretend_modules
    check_tracker.pretend_modules = lambda played: real(Frames())
    sys.modules["oled"] = None
    try:
        check_tracker.run_player(folder, source)
    finally:
        check_tracker.pretend_modules = real
        del sys.modules["oled"], builtins.OLED_NOTE, builtins.OLED_LEVEL
    return heights


def board_pictures(folder, heights):
    """oled.py's own drawing, through the same moments as OLED_JS: the pages after each one."""
    with open(os.path.join(SINGLE, "player", "oled.py"), encoding="utf-8") as f:
        source = f.read()
    clock = [0]
    oled = load_oled(source, PretendScreen(), [False], clock)
    song, patterns, data = read_song(folder)
    now, notes, levels = [0, 0, 0, 0], [0] * 4, [0.0] * 4
    screen = oled.Screen(0x3C, song, patterns, data, now, notes, levels)
    pictures = bytearray()

    def keep():
        for p in range(8):
            pictures.extend(screen.pages[p][1:129])

    keep()
    rows, k = [], 0
    for position, number in enumerate(song["order"]):
        for r in range(patterns[number][0]):
            k += 1
            now[0], now[1], now[2], now[3] = position, number, r, k
            screen.draw_place()
            screen.draw_tracker()
            keep()
            rows.append((position, number, r))
    screen.show_effect(1)
    keep()
    bars = [heights[i:i + 4] for i in range(0, len(heights), 32)]   # every 8 frames: ~33 ms, as on the board
    for h in bars:
        for v in range(4):
            notes[v] = 1 if h[v] else 0
            levels[v] = (h[v] + 0.5) / 48   # so int(level * 48) is exactly h
        screen.draw_bars()
        keep()
    screen.show_effect(0)
    keep()
    bright = []
    for k, (position, number, r) in enumerate(rows):
        now[0], now[1], now[2], now[3] = position, number, r, now[3] + 1
        screen.flash(clock[0])
        bright.append(screen.bright)
        for f in range(3):
            clock[0] += 15
            screen.flash(clock[0])
            bright.append(screen.bright)
    return {"rows": rows, "heights": bars}, bytes(pictures), bright


def copies_draw_the_same(folder):
    """Each shortened board copy, run step by step through a few moments, against the full oled.py."""
    with open(os.path.join(TRACKER, "board_oled.js"), encoding="utf-8") as f:
        js = f.read()
    copies = json.loads(js[js.index("{"):js.rindex("}") + 1])
    with open(os.path.join(SINGLE, "player", "oled.py"), encoding="utf-8") as f:
        full = f.read()
    song = read_song(folder)
    different = []
    for name, copy in copies.items():
        effects = tuple(e for e in ("tracker", "bars") if e in name.split("+"))
        flash = "flash" in name
        shots = []
        for source in (copy, full):
            if source is full:
                source = source.replace('EFFECTS = ("tracker", "bars")', "EFFECTS = " + repr(effects))
                if not flash:
                    source = source.replace("    def flash(self, ms):", "    def flash(self, ms):\n        return False")
            screen, touch, clock = PretendScreen(), [False], [0]
            oled = load_oled(source, screen, touch, clock)
            now, notes, levels = [0, 0, 0, 0], [0] * 4, [0.0] * 4
            s = oled.start(song[0], song[1], song[2], now, notes, levels)
            order = song[0]["order"]

            def run(n):
                for i in range(n):
                    clock[0] += 2
                    s.step()

            picture = []
            for e in range(len(effects)):
                if e:
                    touch[0] = True
                    run(40)
                    touch[0] = False
                    run(40)
                for k, (position, row) in enumerate([(0, 0), (0, 1), (0, 5), (3, 30), (5, 63)]):
                    position = min(position, len(order) - 1)
                    row = min(row, song[1][order[position]][0] - 1)
                    now[0], now[1], now[2], now[3] = position, order[position], row, now[3] + 1
                    notes[:] = [49, 30, 61, 49 if k % 2 else 0]
                    levels[:] = [1.0, 0.5, 0.25 * k / 4, 0.8]
                    run(300)
                    picture.append(bytes(screen.ram))
            shots.append(picture)
        if shots[0] != shots[1]:
            different.append(name)
    return different


def main():
    songs = [os.path.join(SINGLE, "player", "song.py")] + sorted(glob.glob(os.path.join(SINGLE, "songs", "*.py")))
    problems = 0
    with tempfile.TemporaryDirectory() as work:
        for n, path in enumerate(songs):
            name = os.path.basename(path)
            folder = os.path.join(work, str(n))
            os.makedirs(folder)
            with open(os.path.join(folder, "song.bin"), "wb") as f:
                f.write(compile_song.pack(compile_song.read_text(path)))
            heights = board_heights(folder)
            moves, pictures, bright = board_pictures(folder, heights)
            moves_json, out = os.path.join(folder, "moves.json"), os.path.join(folder, "page.json")
            with open(moves_json, "w") as f:
                json.dump(moves, f)
            check_tracker.node(OLED_JS, os.path.join(TRACKER, "song.js"), os.path.join(TRACKER, "player.js"),
                               os.path.join(TRACKER, "oled.js"), path, moves_json, out)
            with open(out) as f:
                page = json.load(f)
            same_heights = page["heights"] == heights
            same_pictures = base64.b64decode(page["pictures"]) == pictures
            same_bright = page["bright"] == bright
            different = copies_draw_the_same(folder)
            ok = same_heights and same_pictures and same_bright and not different
            problems += not ok
            print("{:<20} heights {} ({:,} frames), pictures {} ({:,}), flash {}, board copies {}".format(
                name, "same" if same_heights else "DIFFERENT", len(heights) // 4,
                "same" if same_pictures else "DIFFERENT", len(pictures) // 1024,
                "same" if same_bright else "DIFFERENT", "same" if not different else "DIFFERENT: " + ", ".join(different)))
    if problems:
        print("The pretend screen doesn't match: change tracker/oled.js (or player.js's heights) to match oled.py.")
        return 1
    print("The pretend screen draws what the board draws.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
