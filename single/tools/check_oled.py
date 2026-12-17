"""Check that the tracker page's pretend OLED screen draws exactly what player/oled.py draws on the board.

The page has JavaScript copies (tracker/oled.js: the drawing; tracker/player.js: what the player shares with the
screen), and the board gets shortened copies of oled.py with only the effect picked (tracker/board_oled.js). After
changing oled.py, change oled.js the same way, run tools/make_editor_copy.py, then run this. For every song in
player/ and songs/ (noise swapped for a triangle wave in both, as in check_tracker.py: the page's noise uses other
random numbers) it checks:
    1. what the player shares, every frame: player.js gives each voice the same bar height, note, loudness and
       sound as the player's voice_note, voice_level and voice_sound (the player runs here with pretend
       micro:bit modules);
    2. the pictures: oled.js draws the same dots as oled.py, page for page, each from its own run of the song:
       the tracker view at every row, the beat flash's brightness, and the bars, notes, waves and scope every
       8 frames (about 33 ms);
    3. the board's copies: each of the ten shortened copies puts the same dots on a pretend screen as the full
       oled.py (both run as on the board, step by step, through the same few moments of the song).

Usage (from the single/ folder; needs Node.js, https://nodejs.org, for the JavaScript):
    python tools/check_oled.py
"""

import base64
import builtins
import glob
import json
import os
import sys
import tempfile
import types

sys.dont_write_bytecode = True
import check_tracker  # noqa: E402 (the pretend player run, and the tracker's paths)
import compile_song  # noqa: E402
import make_editor_copy  # noqa: E402 (the effects' names)

SINGLE, TRACKER = check_tracker.SINGLE, check_tracker.TRACKER
EVERY = 8   # frames between pictures of the bars, notes, waves and scope

# The JavaScript side: what player.js records, and oled.js's pictures, at the same moments as the Python.
OLED_JS = """
const [songJs, playerJs, oledJs, songPy, movesJson, out] = process.argv.slice(1);
const Song = require(songJs), Player = require(playerJs), Oled = require(oledJs), fs = require("fs");
const song = Song.readText(fs.readFileSync(songPy, "utf8"));
const moves = JSON.parse(fs.readFileSync(movesJson, "utf8"));
const run = Player.render(song);
const pictures = {};
const keep = (name, screen) => { pictures[name].push(...[].concat(...screen.pages.slice(2).map(p => Array.from(p)))); };
for (const effect of ["tracker", "bars", "notes", "waves", "scope"]) {
    pictures[effect] = [];
    const screen = Oled.make(song, effect, 0);
    if (effect === "tracker") {
        for (const [position, number, row] of moves.rows) { screen.place(position, number); screen.tracker(number, row); keep(effect, screen); }
        continue;
    }
    for (const frame of moves.frames) {
        const f = frame * 4;
        if (effect === "bars") screen.bars(run.heights.subarray(f, f + 4));
        if (effect === "notes") screen.notes(run.notes.subarray(f, f + 4));
        if (effect === "waves") screen.waves(run.voiceSounds.slice(f, f + 4), Array.from(run.louds.subarray(f, f + 4), n => n / 4096));
        if (effect === "scope") screen.scope(run.samples.subarray(frame * 32 - 32, frame * 32), run.samples.subarray(frame * 32, frame * 32 + 32));
        keep(effect, screen);
    }
}
const flash = Oled.make(song, "tracker", 4), bright = [];
for (const [position, number, row] of moves.rows) {
    const cell = song.patterns[number][row][3];
    flash.beat(cell ? cell[0] : 0); bright.push(flash.bright);
    for (let k = 0; k < 3; k++) { flash.fade(); bright.push(flash.bright); }
}
for (const name in pictures) pictures[name] = Buffer.from(pictures[name]).toString("base64");
fs.writeFileSync(out, JSON.stringify({heights: Array.from(run.heights), notes: Array.from(run.notes),
                                      louds: Array.from(run.louds), pictures, bright}));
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
        else:                   # 0x40: dots, left to right in the columns set, then the next page
            for b in buffer[1:]:
                self.ram[self.p * 128 + self.c] = b
                self.c += 1
                if self.c > self.c1:
                    self.c, self.p = self.c0, self.p + 1
                    if self.p > self.p1:
                        self.p = self.p0

    def blue(self):
        return bytes(self.ram[256:])


def load_oled(source, screen, clock):
    """oled.py (or a copy of it) as a module, with a pretend I2C and a pretend clock."""
    microbit = types.ModuleType("microbit")
    microbit.i2c = types.SimpleNamespace(init=lambda **k: None, scan=lambda: [0x3C], write=screen.write)
    microbit.pin19 = microbit.pin20 = None
    saved = sys.modules.get("microbit")
    sys.modules["microbit"] = microbit
    module = types.ModuleType("oled")
    try:
        exec(compile(source, "oled.py", "exec"), module.__dict__)
    finally:
        if saved is None:
            del sys.modules["microbit"]
        else:
            sys.modules["microbit"] = saved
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


def board_run(folder):
    """The player run once round the song: every frame, what it shares with the screen (each voice's note,
    level, and its sound's first 30 samples) and the samples for the speaker."""
    note, level, sound = [0] * 4, [0.0] * 4, [None] * 4
    record = {"notes": [], "levels": [], "sounds": [], "samples": bytearray()}

    class Frames(list):
        def extend(self, samples):   # the pretend speaker takes a frame: note what's shared at that moment
            record["notes"].append(tuple(note))
            record["levels"].append(tuple(level))
            record["sounds"].append(tuple(bytes(s[0][:30]) for s in sound))
            record["samples"].extend(samples)

    with open(os.path.join(SINGLE, "player", "main.py"), encoding="utf-8") as f:
        source = f.read()
    for old, new in (("voice_note = [0] * VOICES", "voice_note = OLED_NOTE"),
                     ("voice_level = [0.0] * VOICES", "voice_level = OLED_LEVEL"),
                     ("voice_sound = [SILENCE] * VOICES", "voice_sound = OLED_SOUND")):
        assert source.count(old) == 1, "main.py's line has changed: " + old
        source = source.replace(old, new)
    builtins.OLED_NOTE, builtins.OLED_LEVEL, builtins.OLED_SOUND = note, level, sound
    real = check_tracker.pretend_modules
    check_tracker.pretend_modules = lambda played: real(Frames())
    sys.modules["oled"] = None
    try:
        check_tracker.run_player(folder, source)
    finally:
        check_tracker.pretend_modules = real
        del sys.modules["oled"], builtins.OLED_NOTE, builtins.OLED_LEVEL, builtins.OLED_SOUND
    return record


def board_pictures(folder, run):
    """oled.py's own drawing, at the same moments as OLED_JS: the blue pages after each picture."""
    with open(os.path.join(SINGLE, "player", "oled.py"), encoding="utf-8") as f:
        source = f.read()
    song, patterns, data = read_song(folder)
    rows = []
    for position, number in enumerate(song["order"]):
        for r in range(patterns[number][0]):
            rows.append((position, number, r))
    frames = list(range(EVERY, len(run["notes"]), EVERY))
    pictures = {}
    for effect in make_editor_copy.OLED_EFFECTS:
        screen, clock = PretendScreen(), [0]
        oled = load_oled(source, screen, clock)
        now, notes, levels, sounds = [0, 0, 0, 0, None], [0] * 4, [0.0] * 4, [None] * 4
        outs = [None, None]
        s = oled.Screen(0x3C, song, patterns, data, now, notes, levels, sounds, outs)
        picture = bytearray()

        def keep():
            if effect == "notes":   # the notes go straight to the screen: its memory is the picture
                picture.extend(screen.blue())
            else:
                for p in range(2, 8):
                    picture.extend(s.pages[p][1:129])

        if effect == "tracker":
            for k, (position, number, r) in enumerate(rows):
                now[0], now[1], now[2], now[3] = position, number, r, k + 1
                s.draw_place()
                s.draw_tracker()
                keep()
        for frame in frames if effect != "tracker" else ():
            notes[:] = run["notes"][frame]
            levels[:] = run["levels"][frame]
            if effect == "bars":
                s.draw_bars()
            elif effect == "notes":
                s.draw_notes()
            elif effect == "waves":
                sounds[:] = [[samples] for samples in run["sounds"][frame]]
                s.draw_waves()
            else:
                outs[0] = run["samples"][frame * 32 - 32:frame * 32]
                outs[1] = run["samples"][frame * 32:frame * 32 + 32]
                now[4] = outs[1]
                s.draw_scope()
            keep()
        pictures[effect] = bytes(picture)
    # The beat flash: at each row, then fading 3 times, 15 ms apart.
    screen, clock = PretendScreen(), [0]
    oled = load_oled(source, screen, clock)
    now = [0, 0, 0, 0, None]
    s = oled.Screen(0x3C, song, patterns, data, now, [0] * 4, [0.0] * 4, [None] * 4, [None, None])
    bright = []
    for k, (position, number, r) in enumerate(rows):
        now[0], now[1], now[2], now[3] = position, number, r, k + 1
        s.flash(clock[0])
        bright.append(s.bright)
        for f in range(3):
            clock[0] += 15
            s.flash(clock[0])
            bright.append(s.bright)
    return {"rows": rows, "frames": frames}, pictures, bright


def copies_draw_the_same(folder, run):
    """Each shortened board copy, run step by step through a few moments, against the full oled.py."""
    with open(os.path.join(TRACKER, "board_oled.js"), encoding="utf-8") as f:
        js = f.read()
    copies = json.loads(js[js.index("{"):js.rindex("}") + 1])
    with open(os.path.join(SINGLE, "player", "oled.py"), encoding="utf-8") as f:
        full = f.read()
    song = read_song(folder)
    order = song[0]["order"]
    different = []
    for name, copy in copies.items():
        effect, flash = name.split("+")[0], name.endswith("+flash")
        shots = []
        for source in (copy, full):
            if source is full:
                source = source.replace('EFFECT = "tracker"', 'EFFECT = "%s"' % effect)
                if not flash:
                    source = source.replace("    def flash(self, ms):", "    def flash(self, ms):\n        return False")
            screen, clock = PretendScreen(), [0]
            oled = load_oled(source, screen, clock)
            now, notes, levels, sounds, outs = [0, 0, 0, 0, None], [0] * 4, [0.0] * 4, [None] * 4, [None, None]
            s = oled.start(song[0], song[1], song[2], now, notes, levels, sounds, outs)
            picture = []
            for k, (position, row) in enumerate([(0, 0), (0, 1), (0, 5), (3, 30), (5, 63)]):
                position = min(position, len(order) - 1)
                row = min(row, song[1][order[position]][0] - 1)
                frame = min(len(run["notes"]) - 1, 40 + k * 97)
                now[0], now[1], now[2], now[3] = position, order[position], row, now[3] + 1
                notes[:] = run["notes"][frame]
                levels[:] = run["levels"][frame]
                sounds[:] = [[samples] for samples in run["sounds"][frame]]
                outs[0] = run["samples"][frame * 32 - 32:frame * 32]
                outs[1] = now[4] = run["samples"][frame * 32:frame * 32 + 32]
                for i in range(300):
                    clock[0] += 2
                    s.step()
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
            with open(path, encoding="utf-8") as f:
                text = f.read().replace("wave noise", "wave triangle")
            quiet = os.path.join(folder, "song.py")
            with open(quiet, "w", encoding="utf-8") as f:
                f.write(text)
            with open(os.path.join(folder, "song.bin"), "wb") as f:
                f.write(compile_song.pack(compile_song.read_text(quiet)))
            run = board_run(folder)
            moves, pictures, bright = board_pictures(folder, run)
            moves_json, out = os.path.join(folder, "moves.json"), os.path.join(folder, "page.json")
            with open(moves_json, "w") as f:
                json.dump(moves, f)
            check_tracker.node(OLED_JS, os.path.join(TRACKER, "song.js"), os.path.join(TRACKER, "player.js"),
                               os.path.join(TRACKER, "oled.js"), quiet, moves_json, out)
            with open(out) as f:
                page = json.load(f)
            heights = [min(48, int(l[v] * 48)) if note[v] else 0
                       for note, l in zip(run["notes"], run["levels"]) for v in range(4)]
            same_shared = (page["heights"] == heights and
                           page["notes"] == [c for note in run["notes"] for c in note] and
                           page["louds"] == [round(x * 4096) for l in run["levels"] for x in l])
            different = [e for e in pictures if base64.b64decode(page["pictures"][e]) != pictures[e]]
            same_bright = page["bright"] == bright
            copies = copies_draw_the_same(folder, run)
            ok = same_shared and not different and same_bright and not copies
            problems += not ok
            print("{:<20} shared {} ({:,} frames), pictures {}, flash {}, board copies {}".format(
                name, "same" if same_shared else "DIFFERENT", len(run["notes"]),
                "same" if not different else "DIFFERENT: " + ", ".join(different),
                "same" if same_bright else "DIFFERENT", "same" if not copies else "DIFFERENT: " + ", ".join(copies)))
    if problems:
        print("The pretend screen doesn't match: change tracker/oled.js (or player.js) to match oled.py.")
        return 1
    print("The pretend screen draws what the board draws.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
