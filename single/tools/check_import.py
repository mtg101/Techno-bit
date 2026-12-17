"""Check the tracker page's importer (tracker/import.js): .mod and .xm files into our songs.

Four checks:
    1. The band's six .xm files (band/mods/, ours): channels 1-4 imported must give exactly the songs
       tools/band_to_song.py makes from them, cell for cell (once the band's own rule is applied to both: a track
       with nothing on a pattern's first row is stopped there, because the band starts each pattern fresh).
    2. A test .mod made here (6 channels, so 4 are picked): ProTracker notes, sample volumes, notes with and without
       a sample, every effect we keep, ones we drop, and a channel left out. Each cell's result is written below by
       hand.
    3. A test .xm made here (5 channels): instruments with two samples (the note picks which), the volume column,
       key off, packed and unpacked cells, a 32-row pattern, speed and bpm. Also written below by hand.
    4. The stand-ins: a test .mod whose samples are made here with a known sound (square waves of known
       pitch, noise, a low thump) and names, and an .xm with a 16-bit sample: the guess for each (which of our
       instruments, and how many semitones to move its notes) must be the one written below. Then importing
       with those choices: a drum's notes become C-4, a shifted instrument's notes move.

Usage (from the single/ folder; needs Node.js, https://nodejs.org, for the JavaScript):
    python tools/check_import.py
"""

import json
import math
import os
import random
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True  # no __pycache__ folder from importing band_to_song
import band_to_song  # noqa: E402 (after the line above, on purpose)

HERE = os.path.dirname(os.path.abspath(__file__))
TRACKER = os.path.join(HERE, "..", "..", "tracker")
BAND_TUNES = ["korobeiniki", "canon", "ode_to_joy", "midnight_diner", "manic_miner", "major_general"]

# Import a file with the channels given; print the song as JSON: each pattern's cells as text, and the rest.
IMPORT_JS = """
const Song = require(process.argv[1]), Importer = require(process.argv[2]), fs = require("fs");
const module_ = Importer.read(new Uint8Array(fs.readFileSync(process.argv[3])), process.argv[3]);
const {song, report} = Importer.toSong(module_, JSON.parse(process.argv[4]));
const s = Song.readText(Song.writeText(song), "imported");   // through the text: a saved song's checks
const cells = {};
for (const [p, rows] of Object.entries(s.patterns)) rows.forEach((row, r) => row.forEach((c, v) => {
    if (!Song.isEmptyCell(c)) cells[p + " " + r + " " + (v + 1)] = Song.cellText(c);
}));
const instruments = {};
for (const [n, inst] of Object.entries(s.instruments)) instruments[n] = inst.name;
console.log(JSON.stringify({title: s.title, bpm: s.bpm, speed: s.speed, order: s.order, restart: s.restart,
    rows: Object.fromEntries(Object.entries(s.patterns).map(([p, rows]) => [p, rows.length])),
    busiest: Importer.busiest(module_), instruments, cells, report: Importer.reportLines(report)}));
"""

# The band's files: import channels 1-4, apply the band's row-0 rule, compare with band_to_song's song.
BAND_JS = """
const Song = require(process.argv[1]), Importer = require(process.argv[2]), fs = require("fs");
const {song} = Importer.toSong(Importer.read(new Uint8Array(fs.readFileSync(process.argv[3])), "band.xm"), [0, 1, 2, 3]);
for (const p of Object.values(song.patterns)) for (let v = 0; v < 4; v++) {
    const c = p[0][v];
    if (!c || !c[0]) p[0][v] = [97, 0, c ? c[2] : null, c ? c[3] : null];
}
const got = Song.readText(Song.writeText(song), "imported"), want = Song.readText(fs.readFileSync(process.argv[4], "utf8"), "band");
let cells = 0, different = 0;
const problems = [];
for (const k of ["bpm", "speed", "restart"]) if (got[k] !== want[k]) problems.push(k);
if (JSON.stringify(got.order) !== JSON.stringify(want.order)) problems.push("order");
for (const [p, rows] of Object.entries(want.patterns)) {
    const mine = got.patterns[p];
    if (!mine || mine.length !== rows.length) { problems.push("pattern " + p); continue; }
    rows.forEach((row, r) => row.forEach((c, v) => { cells++; if (Song.cellText(c) !== Song.cellText(mine[r][v])) different++; }));
}
console.log(JSON.stringify({cells, different, problems}));
"""


# The stand-ins: guess each sample's instrument, then import with those choices (drums on C-4, shifts).
GUESS_JS = """
const Song = require(process.argv[1]), Importer = require(process.argv[2]), fs = require("fs");
const module_ = Importer.read(new Uint8Array(fs.readFileSync(process.argv[3])), process.argv[3]);
const guesses = {};
const choices = {};
for (const used of Importer.instrumentsUsed(module_, [0])) {
    const g = Importer.guess(module_, used.number, used.mostNote);
    guesses[used.number] = g;
    choices[used.number] = {inst: null, shift: g.shift, drum: g.drum, standin: g.kind};
}
const {song} = Importer.toSong(module_, [0], choices);
const s = Song.readText(Song.writeText(song), "imported");
const notes = s.patterns[0].filter(row => row[0] && row[0][0] >= 1).map(row => Song.noteName(row[0][0]));
console.log(JSON.stringify({guesses, notes}));
"""


def node(script, *args):
    out = subprocess.run(["node", "-e", script] + list(args), check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


# --- A test .mod ---

# ProTracker's periods (finetune 0) for C-1 to B-3. Its C-2 plays a sample as fast as XM's C-4, so we expect a
# ProTracker note two octaves up: C-1 -> C-3, C-2 -> C-4, B-3 -> B-5.
PERIODS = [856, 808, 762, 720, 678, 640, 604, 570, 538, 508, 480, 453,
           428, 404, 381, 360, 340, 320, 302, 285, 269, 254, 240, 226,
           214, 202, 190, 180, 170, 160, 151, 143, 135, 127, 120, 113]
LETTERS = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]


def period(name):
    return PERIODS[LETTERS.index(name[:2]) + (int(name[2]) - 1) * 12]


MOD_SAMPLES = [("Bass Drum", 64), ("lead synth!", 40), ("", 64)]   # name, volume (sample 3 has no name)
# (pattern, row, channel): (ProTracker note or None, sample, effect, amount)
MOD_CELLS = {
    (0, 0, 0): ("C-2", 1, 0, 0),
    (0, 0, 2): ("A-3", 2, 0x0, 0x47),
    (0, 1, 2): (None, 0, 0xA, 0x02),
    (0, 2, 2): ("E-3", 0, 0, 0),
    (0, 3, 3): ("C-1", 3, 0xC, 0x20),
    (0, 4, 3): ("G-1", 0, 0, 0),
    (0, 5, 5): (None, 2, 0, 0),
    (0, 6, 5): (None, 0, 0x4, 0x34),
    (0, 7, 5): (None, 0, 0xE, 0xC3),
    (0, 8, 5): (None, 0, 0xE, 0x93),
    (0, 9, 5): (None, 0, 0xF, 0x03),
    (0, 10, 5): (None, 0, 0xF, 0x00),
    (0, 11, 5): ("D-2", 0, 0x3, 0x10),
    (0, 12, 5): (None, 0, 0x5, 0x04),
    (0, 13, 5): (None, 0, 0xB, 0x01),
    (0, 14, 1): ("C-2", 1, 0, 0),
    (0, 15, 5): (None, 0, 0xD, 0x10),
    (1, 0, 0): ("B-3", 1, 0, 0),
}
MOD_PICKED = [0, 2, 3, 5]   # channels 1, 3, 4 and 6 become tracks 1-4
# What each cell must become ("pattern row track": our cell).
MOD_EXPECTED = {
    "0 0 1": "C-4 01 ... ...",   # C-2 -> C-4, sample 1 at its own volume (64: nothing to write)
    "0 0 2": "A-5 02 v40 047",   # sample 2's own volume is 40; arpeggio kept
    "0 1 2": "... .. ... A02",   # volume slide kept
    "0 2 2": "E-5 .. ... ...",   # a note alone after a slide: the volume isn't known, so nothing written
    "0 3 3": "C-3 03 ... C20",   # C-1 -> C-3; Cxx sets the volume (32)
    "0 4 3": "G-3 .. v32 ...",   # a note alone keeps the channel's volume (32): our player needs it written
    "0 5 4": "... 02 v40 ...",   # a sample alone sets its volume
    # row 6: vibrato (4xx) dropped, nothing left
    "0 7 4": "... .. ... EC3",   # cut kept
    # row 8: retrigger (E9x) dropped
    "0 9 4": "... .. ... F03",   # speed kept
    # row 10: F00 (ProTracker: stop) left out
    "0 11 4": "D-4 .. v40 310",  # pitch slide kept, for later; a note alone keeps the volume sample 2 set on row 5
    "0 12 4": "... .. ... A04",  # 5xy: its volume slide kept
    "0 13 4": "... .. ... B01",  # jump kept
    "0 15 4": "... .. ... D10",  # pattern break kept
    "1 0 1": "B-5 01 ... ...",   # B-3 -> B-5
}
MOD_OTHER = {"title": "Test MOD", "bpm": 125, "speed": 6, "order": [0, 1, 0], "restart": 0,
             "rows": {"0": 64, "1": 64}, "instruments": {"1": "Bass_Drum", "2": "lead_synth", "3": "sample03"}}


def mod_file():
    channels = 6
    out = bytearray(b"Test MOD".ljust(20, b"\0"))
    for s in range(31):
        name, volume = MOD_SAMPLES[s] if s < len(MOD_SAMPLES) else ("", 0)
        length = 8 if s < len(MOD_SAMPLES) else 0
        out += name.encode().ljust(22, b"\0") + struct.pack(">HbBHH", length // 2, 0, volume, 0, 1)
    order = [0, 1, 0]
    out += bytes([len(order), 127]) + bytes(order).ljust(128, b"\0") + b"6CHN"
    for p in range(2):
        for r in range(64):
            for c in range(channels):
                note, sample, fx, amount = MOD_CELLS.get((p, r, c), (None, 0, 0, 0))
                per = period(note) if note else 0
                out += bytes([(sample & 0xF0) | (per >> 8), per & 0xFF, ((sample & 15) << 4) | fx, amount])
    out += bytes(8 * len(MOD_SAMPLES))
    return bytes(out)


# --- Test samples, for the stand-ins ---

def square(period, length, loud=100):
    return [loud if (i % period) < period // 2 else -loud for i in range(length)]


random.seed(5)
NOISE = [random.randint(-100, 100) for _ in range(2000)]
THUMP = [int(110 * math.exp(-i / 900) * math.sin(2 * math.pi * 60 * i / 8287)) for i in range(3000)]
# name, the sound (8-bit), loops; each played once, at ProTracker's C-2 (our C-4, 8,287 samples a second)
GUESS_SAMPLES = [("", square(32, 1024), True), ("", square(128, 1024), True), ("", NOISE[:1200], False),
                 ("", THUMP, False), ("Snare 2", NOISE, False), ("BassDrum", THUMP, False),
                 ("slap bass", square(64, 1024), True)]
# What each should be guessed as: (our instrument, semitones to move its notes). 32 samples a cycle at 8,287 a
# second is 259 Hz: C-4 (262 Hz), so no move. 128 a cycle is two octaves lower (-24); 64, one (-12).
GUESS_EXPECTED = {1: ("lead", 0), 2: ("bass", -24), 3: ("hat", 0), 4: ("kick", 0), 5: ("snare", 0), 6: ("kick", 0),
                  7: ("bass", -12)}
# The notes imported with those choices: drums on C-4, the others moved.
GUESS_NOTES = ["C-4", "C-2", "C-4", "C-4", "C-4", "C-4", "C-3"]


def guess_mod():
    out = bytearray(b"Samples".ljust(20, b"\0"))
    for s in range(31):
        if s < len(GUESS_SAMPLES):
            name, sound, loops = GUESS_SAMPLES[s]
            out += name.encode().ljust(22, b"\0") + struct.pack(">HbBHH", len(sound) // 2, 0, 64, 0, len(sound) // 2 if loops else 1)
        else:
            out += bytes(22) + struct.pack(">HbBHH", 0, 0, 0, 0, 1)
    out += bytes([1, 127]) + bytes(128) + b"M.K."
    for r in range(64):
        for c in range(4):
            if c == 0 and r < len(GUESS_SAMPLES):
                sample, per = r + 1, 428
                out += bytes([(sample & 0xF0) | (per >> 8), per & 0xFF, (sample & 15) << 4, 0])
            else:
                out += bytes(4)
    for name, sound, loops in GUESS_SAMPLES:
        out += bytes(v & 0xFF for v in sound)
    return bytes(out)


def guess_xm():
    """One instrument, one 16-bit looping sample, stored as XM does: each value as the change from the one
    before. A square wave 50 samples a cycle: at 8,363 a second (XM's C-4), 167 Hz, 8 semitones below C-4."""
    out = bytearray(b"Extended Module: " + b"Sixteen".ljust(20, b"\0") + b"\x1a" + b"check_import".ljust(20, b"\0"))
    out += struct.pack("<HIHHHHHHHH", 0x0104, 276, 1, 0, 1, 1, 1, 1, 6, 125) + bytes(256)
    data = bytes([0x83, 49, 1])   # C-4, instrument 1
    data += bytes([0x80]) * 63
    out += struct.pack("<IBHH", 9, 0, 64, len(data)) + data
    sound = square(50, 1000, 20000)
    deltas, old = bytearray(), 0
    for v in sound:
        deltas += struct.pack("<h", ((v - old + 32768) & 65535) - 32768)
        old = v
    header = struct.pack("<I", 243) + b"".ljust(22, b"\0") + struct.pack("<BHI", 0, 1, 40) + bytes(96)
    out += header.ljust(243, b"\0")
    out += struct.pack("<IIIBbBBbB", len(deltas), 0, len(deltas), 64, 0, 0x11, 128, 0, 0) + b"".ljust(22, b"\0")
    out += deltas
    return bytes(out)


def check_guesses(work, song_js, import_js):
    problems = 0
    for label, make, expected, notes in [("samples.mod", guess_mod, GUESS_EXPECTED, GUESS_NOTES),
                                         ("sixteen.xm", guess_xm, {1: ("bass", -8)}, ["E-3"])]:
        path = os.path.join(work, label)
        with open(path, "wb") as f:
            f.write(make())
        got = node(GUESS_JS, song_js, import_js, path)
        bad = []
        for n, (kind, shift) in expected.items():
            g = got["guesses"].get(str(n))
            if not g or g["kind"] != kind or g["shift"] != shift:
                bad.append("sample {}: {} (expected {} {:+d})".format(n, g and "{} {:+d} ({} Hz, {})".format(
                    g["kind"], g["shift"], g["hz"], g["why"]), kind, shift))
        if got["notes"] != notes:
            bad.append("notes {} (expected {})".format(got["notes"], notes))
        print("{:<16} {}".format(label, "as expected ({} sample{})".format(len(expected), "" if len(expected) == 1 else "s") if not bad else "DIFFERENT"))
        for line in bad:
            print("    " + line)
        for n, g in sorted(got["guesses"].items(), key=lambda kv: int(kv[0])):
            print("    sample {}: {} {:+d}, {} Hz: {}".format(n, g["kind"], g["shift"], g["hz"], g["why"]))
        problems += len(bad)
    return problems


# --- A test .xm ---

# Instrument 1 "piano" has two samples: notes below C-4 play sample 1 (volume 48), C-4 and up sample 2 (64).
# Instrument 2 "kick" has one (64).
# (row, channel): (note, instrument, volume column, effect, amount). 97 is key off.
XM_CELLS = {
    (0, 0): (49, 1, 0, 0, 0),
    (1, 0): (37, 1, 0, 0, 0),
    (2, 0): (39, 0, 0, 0, 0),
    (3, 0): (0, 0, 0x30, 0, 0),
    (4, 0): (0, 0, 0x62, 0, 0),
    (5, 0): (0, 0, 0x74, 0xC, 0x10),
    (6, 0): (97, 1, 0, 0, 0),
    (7, 0): (0, 0, 0xA4, 0, 0),
    (8, 1): (53, 2, 0, 0xA, 0x10),
    (9, 1): (0, 0, 0, 16, 0x20),
    (10, 1): (0, 0, 0, 0xE, 0xD2),
    (11, 1): (0, 0, 0, 20, 0x00),
    (12, 3): (60, 2, 0, 0, 0),
    (13, 4): (61, 1, 0x50, 0, 0),
}
XM_PICKED = [0, 1, 2, 4]
XM_EXPECTED = {
    "0 0 1": "C-4 01 ... ...",   # C-4 plays sample 2 (volume 64)
    "0 1 1": "C-3 01 v48 ...",   # C-3 plays sample 1 (volume 48)
    "0 2 1": "D-3 .. v48 ...",   # a note alone keeps the channel's volume
    "0 3 1": "... .. v32 ...",   # the volume column sets 32
    "0 4 1": "... .. ... A02",   # the volume column's slide down becomes A02
    "0 5 1": "... .. ... C10",   # an effect already there: the volume column's slide is dropped
    "0 6 1": "=== .. ... ...",   # key off: === (its instrument number isn't needed)
    # row 7: the volume column's vibrato dropped
    "0 8 2": "E-4 02 ... A10",
    # row 9: global volume (Gxx) dropped
    "0 10 2": "... .. ... ED2",
    # row 11: key off (Kxx) dropped
    # row 12: channel 4 left out
    "0 13 4": "C-5 01 v64 ...",  # the volume column (64) wins over the sample's own
}
XM_OTHER = {"title": "Test XM", "bpm": 140, "speed": 4, "order": [0], "restart": 0, "rows": {"0": 32},
            "instruments": {"1": "piano", "2": "kick"}}


def xm_file():
    channels, rows = 5, 32
    out = bytearray(b"Extended Module: " + b"Test XM".ljust(20, b"\0") + b"\x1a" + b"check_import".ljust(20, b"\0"))
    out += struct.pack("<HIHHHHHHHH", 0x0104, 276, 1, 0, channels, 1, 2, 1, 4, 140) + bytes([0]).ljust(256, b"\0")
    data = bytearray()
    for r in range(rows):
        for c in range(channels):
            note, inst, vol, fx, amount = XM_CELLS.get((r, c), (0, 0, 0, 0, 0))
            if note and inst and vol and fx and amount:
                data += bytes([note, inst, vol, fx, amount])          # all five: unpacked
            elif note and inst and not (vol or fx or amount) and r % 2:
                data += bytes([note, inst, 0, 0, 0])                  # unpacked with zeros, some of the time
            else:
                parts = [note, inst, vol, fx, amount]
                data += bytes([0x80 | sum(1 << i for i, x in enumerate(parts) if x)] + [x for x in parts if x])
    out += struct.pack("<IBHH", 9, 0, rows, len(data)) + data
    for name, samples, keymap in [("piano", [(48, "low"), (64, "high")], [0] * 48 + [1] * 48), ("kick", [(64, "kick")], [0] * 96)]:
        header = struct.pack("<I", 243) + name.encode().ljust(22, b"\0") + struct.pack("<BHI", 0, len(samples), 40) + bytes(keymap)
        out += header.ljust(243, b"\0")
        for volume, sample_name in samples:
            out += struct.pack("<IIIBbBBbB", 4, 0, 0, volume, 0, 0, 128, 0, 0) + sample_name.encode().ljust(22, b"\0")
        out += bytes(4 * len(samples))
    return bytes(out)


def compare(label, got, expected, other):
    problems = []
    for key in sorted(set(expected) | set(got["cells"])):
        if expected.get(key) == got["cells"].get(key):
            continue
        problems.append("cell {}: {} (expected {})".format(key, got["cells"].get(key, "nothing"), expected.get(key, "nothing")))
    for k, v in other.items():
        if got[k] != v:
            problems.append("{}: {} (expected {})".format(k, got[k], v))
    print("{:<16} {}".format(label, "as expected ({} cells)".format(len(expected)) if not problems else "DIFFERENT"))
    for p in problems:
        print("    " + p)
    for line in got["report"]:
        print("    report: " + line)
    return len(problems)


def main():
    song_js, import_js = os.path.abspath(os.path.join(TRACKER, "song.js")), os.path.abspath(os.path.join(TRACKER, "import.js"))
    problems = 0
    with tempfile.TemporaryDirectory() as work:
        for name in BAND_TUNES:
            expected = os.path.join(work, name + ".py")
            with open(expected, "w", encoding="utf-8") as f:
                f.write(band_to_song.convert(name))
            xm = os.path.abspath(os.path.join(HERE, "..", "..", "band", "mods", name + ".xm"))
            result = node(BAND_JS, song_js, import_js, xm, expected)
            bad = result["different"] + len(result["problems"])
            problems += bad
            print("{:<16} {}".format(name + ".xm", "the same as band_to_song ({:,} cells)".format(result["cells"]) if not bad else
                                     "DIFFERENT: {} cells, {}".format(result["different"], ", ".join(result["problems"]))))
        for label, make, picked, expected, other in [("test.mod", mod_file, MOD_PICKED, MOD_EXPECTED, MOD_OTHER),
                                                      ("test.xm", xm_file, XM_PICKED, XM_EXPECTED, XM_OTHER)]:
            path = os.path.join(work, label)
            with open(path, "wb") as f:
                f.write(make())
            problems += compare(label, node(IMPORT_JS, song_js, import_js, path, json.dumps(picked)), expected, other)
        problems += check_guesses(work, song_js, import_js)
    if problems:
        print("The importer doesn't do what's expected.")
        return 1
    print("The importer works.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
