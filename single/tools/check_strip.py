"""Check that the tracker page's pretend LED strip lights exactly as player/strip.py does on the board.

The page has JavaScript copies (tracker/strip.js: the colours; tracker/player.js: what the player shares with the
strip), and the board gets shortened copies of strip.py with only the effect picked (tracker/board_strip.js). After
changing strip.py, change strip.js the same way, run tools/make_editor_copy.py, then run this. For every song in
player/ and songs/ it checks:
    1. what the player shares, every frame: player.js gives each voice the same instrument as the player's
       voice_inst (the notes and loudness are checked by check_oled.py);
    2. the colours: strip.js lights the same colours as strip.py, for each effect, on strips of 30, 10, 8 and 3:
       the rainbow at every row of the song, the meter and the track lights every 8 frames (about 33 ms);
    3. the board's copies: each shortened copy lights the same as the full strip.py (both run as on the board,
       step by step, through the same few moments of the song).

Usage (from the single/ folder; needs Node.js, https://nodejs.org, for the JavaScript):
    python tools/check_strip.py
"""

import builtins
import glob
import json
import os
import sys
import tempfile
import types

sys.dont_write_bytecode = True
import check_oled  # noqa: E402 (the song reader)
import check_tracker  # noqa: E402 (the pretend player run, and the tracker's paths)
import compile_song  # noqa: E402
import make_editor_copy  # noqa: E402 (the effects' names)

SINGLE, TRACKER = check_tracker.SINGLE, check_tracker.TRACKER
EVERY = 8              # frames between looks at the song (the meter, the track lights)
STRIP_LENGTHS = (30, 10, 8, 3)

STRIP_JS = """
const [songJs, playerJs, stripJs, songPy, movesJson, out] = process.argv.slice(1);
const Song = require(songJs), Player = require(playerJs), Strip = require(stripJs), fs = require("fs");
const song = Song.readText(fs.readFileSync(songPy, "utf8"));
const moves = JSON.parse(fs.readFileSync(movesJson, "utf8"));
const run = Player.render(song);
const colours = {};
for (const leds of moves.lengths) {
    for (const effect of ["meter", "rainbow", "tracks"]) {
        const strip = Strip.make(effect, leds), seen = [];
        if (effect === "rainbow") {
            for (const [number, row] of moves.rows) {
                strip.rainbow(song.patterns[number][row].map(cell => (cell ? cell[0] : 0)));
                seen.push(strip.colours.map(c => c.join(",")).join(" "));
            }
        } else {
            for (const frame of moves.frames) {
                const f = frame * 4, levels = Array.from(run.louds.subarray(f, f + 4), n => n / 4096);
                if (effect === "meter") strip.meter(run.notes.subarray(f, f + 4), levels);
                else strip.tracks(run.notes.subarray(f, f + 4), run.insts.subarray(f, f + 4), levels);
                seen.push(strip.colours.map(c => c.join(",")).join(" "));
            }
        }
        colours[effect + leds] = seen;
    }
}
fs.writeFileSync(out, JSON.stringify({insts: Array.from(run.insts), colours}));
"""


MADE = []   # every pretend strip made (the board copies' names are shortened: this finds theirs)


class PretendStrip:
    """neopixel.NeoPixel on the PC: keeps the colours, and what was last shown."""
    def __init__(self, pin, n):
        self.leds = [(0, 0, 0)] * n
        self.shown = list(self.leds)
        self.shows = 0
        MADE.append(self)

    def __setitem__(self, i, colour):
        self.leds[i] = tuple(colour)

    def show(self):
        self.shown = list(self.leds)
        self.shows += 1

    def clear(self):
        self.leds = [(0, 0, 0)] * len(self.leds)


def load_strip(source, leds, clock):
    """strip.py (or a copy of it) as a module, with LEDS set, a pretend neopixel and a pretend clock."""
    for line in ("LEDS = 30", "LEDS=30"):
        if line in source:
            source = source.replace(line, line.replace("30", str(leds)), 1)
            break
    else:
        raise AssertionError("strip.py's LEDS line has changed")
    modules = {"microbit": types.SimpleNamespace(pin1=None),
               "neopixel": types.SimpleNamespace(NeoPixel=PretendStrip),
               "time": types.SimpleNamespace(ticks_ms=lambda: clock[0], ticks_diff=lambda a, b: a - b)}
    saved = {name: sys.modules.get(name) for name in modules}
    sys.modules.update(modules)
    module = types.ModuleType("strip")
    try:
        exec(compile(source, "strip.py", "exec"), module.__dict__)
    finally:
        for name, m in saved.items():
            if m is None:
                del sys.modules[name]
            else:
                sys.modules[name] = m
    return module


def board_run(folder):
    """The player once round the song: every frame, each voice's note, level and instrument."""
    note, level, inst = [0] * 4, [0.0] * 4, [0] * 4
    record = {"notes": [], "levels": [], "insts": []}

    class Frames(list):
        def extend(self, samples):
            record["notes"].append(tuple(note))
            record["levels"].append(tuple(level))
            record["insts"].append(tuple(inst))

    with open(os.path.join(SINGLE, "player", "main.py"), encoding="utf-8") as f:
        source = f.read()
    for old, new in (("voice_note = [0] * VOICES", "voice_note = STRIP_NOTE"),
                     ("voice_level = [0.0] * VOICES", "voice_level = STRIP_LEVEL"),
                     ("voice_inst = [0] * VOICES", "voice_inst = STRIP_INST")):
        assert source.count(old) == 1, "main.py's line has changed: " + old
        source = source.replace(old, new)
    builtins.STRIP_NOTE, builtins.STRIP_LEVEL, builtins.STRIP_INST = note, level, inst
    real = check_tracker.pretend_modules
    check_tracker.pretend_modules = lambda played: real(Frames())
    sys.modules["oled"] = sys.modules["strip"] = None
    try:
        check_tracker.run_player(folder, source)
    finally:
        check_tracker.pretend_modules = real
        del sys.modules["oled"], sys.modules["strip"]
        del builtins.STRIP_NOTE, builtins.STRIP_LEVEL, builtins.STRIP_INST
    return record


def song_rows(song, patterns, data):
    """Every row of the song in order, as (pattern, row, its 4 note codes): from song.bin, as main.py's read_row."""
    rows = []
    for number in song["order"]:
        count, at = patterns[number]
        for r in range(count):
            codes = []
            for v in range(4):
                flags = data[at]
                codes.append(data[at + 1] if flags & 1 else 0)
                at = at + 1 + (flags & 1) + (flags >> 1 & 1) + (flags >> 2 & 1) + (flags >> 3 & 1) * 2
            rows.append((number, r, codes))
    return rows


def board_colours(folder, run):
    """strip.py's own colours, at the same moments as STRIP_JS."""
    with open(os.path.join(SINGLE, "player", "strip.py"), encoding="utf-8") as f:
        source = f.read()
    song, patterns, data = check_oled.read_song(folder)
    rows = song_rows(song, patterns, data)
    frames = list(range(EVERY, len(run["notes"]), EVERY))
    colours = {}
    for leds in STRIP_LENGTHS:
        for effect in make_editor_copy.STRIP_EFFECTS:
            module = load_strip(source, leds, [0])
            notes, levels, insts, row_notes = [0] * 4, [0.0] * 4, [0] * 4, bytearray(4)
            s = module.Strip([0, 0, 0, 0, None], notes, levels, insts, row_notes)
            seen = []

            def keep():
                seen.append(" ".join(",".join(str(x) for x in c) for c in s.wanted))

            if effect == "rainbow":
                for number, r, codes in rows:
                    row_notes[:] = bytes(codes)
                    s.rainbow()
                    keep()
            else:
                for frame in frames:
                    notes[:] = run["notes"][frame]
                    levels[:] = run["levels"][frame]
                    insts[:] = run["insts"][frame]
                    s.meter() if effect == "meter" else s.tracks()
                    keep()
            colours[effect + str(leds)] = seen
    return {"rows": [(n, r) for n, r, c in rows], "frames": frames, "lengths": list(STRIP_LENGTHS)}, colours, rows


def copies_light_the_same(folder, run, rows):
    """Each shortened board copy, run step by step through a few moments, against the full strip.py."""
    with open(os.path.join(TRACKER, "board_strip.js"), encoding="utf-8") as f:
        js = f.read()
    copies = json.loads(js[js.index("{"):js.rindex("}") + 1])
    with open(os.path.join(SINGLE, "player", "strip.py"), encoding="utf-8") as f:
        full = f.read()
    different = []
    for effect, copy in copies.items():
        shots = []
        for source in (copy, full.replace('EFFECT = "meter"', 'EFFECT = "%s"' % effect)):
            clock = [0]
            module = load_strip(source, 8, clock)
            now, notes, levels, insts, row_notes = [0, 0, 0, 0, None], [0] * 4, [0.0] * 4, [0] * 4, bytearray(4)
            s = module.start(now, notes, levels, insts, row_notes)
            lights = MADE[-1]
            shown = []
            for k in range(60):
                frame = min(len(run["notes"]) - 1, 40 + k * 37)
                number, r, codes = rows[min(len(rows) - 1, k * 3)]
                now[3] = k + 1
                row_notes[:] = bytes(codes)
                notes[:] = run["notes"][frame]
                levels[:] = run["levels"][frame]
                insts[:] = run["insts"][frame]
                for i in range(20):
                    clock[0] += 5
                    s.step()
                shown.append(tuple(lights.shown))
            shots.append(shown)
        if shots[0] != shots[1]:
            different.append(effect)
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
                text = f.read().replace("wave noise", "wave triangle")   # as check_tracker.py: the same sound
            quiet = os.path.join(folder, "song.py")
            with open(quiet, "w", encoding="utf-8") as f:
                f.write(text)
            with open(os.path.join(folder, "song.bin"), "wb") as f:
                f.write(compile_song.pack(compile_song.read_text(quiet)))
            run = board_run(folder)
            moves, colours, rows = board_colours(folder, run)
            moves_json, out = os.path.join(folder, "moves.json"), os.path.join(folder, "page.json")
            with open(moves_json, "w") as f:
                json.dump(moves, f)
            check_tracker.node(STRIP_JS, os.path.join(TRACKER, "song.js"), os.path.join(TRACKER, "player.js"),
                               os.path.join(TRACKER, "strip.js"), quiet, moves_json, out)
            with open(out) as f:
                page = json.load(f)
            same_insts = page["insts"] == [i for frame in run["insts"] for i in frame]
            different = [k for k in colours if page["colours"][k] != colours[k]]
            copies = copies_light_the_same(folder, run, rows)
            ok = same_insts and not different and not copies
            problems += not ok
            print("{:<20} instruments {}, colours {}, board copies {}".format(
                name, "same" if same_insts else "DIFFERENT",
                "same" if not different else "DIFFERENT: " + ", ".join(different),
                "same" if not copies else "DIFFERENT: " + ", ".join(copies)))
    if problems:
        print("The pretend strip doesn't match: change tracker/strip.js (or player.js) to match strip.py.")
        return 1
    print("The pretend strip lights as the board's does.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
