"""Every song: it compiles the same in Python and in the tracker's JavaScript, it fits a board, and it sounds as it
did when its sound was saved.

The songs: the examples (single/player/song.py and single/songs/*.py, the tracker's Examples menu), and imports:
the band's .xm tunes (band/mods/), the .mod files the tracker's Import guide offers to try (tracker/mods/), and
the two small test files tools/check_import.py makes by hand. An import is made as the importer makes it with its
own guesses (the 4 busiest channels; each sample's shift, and drums on C-4) and plain squares for the sounds.

For each song:
    compiles  compile_song.py (Python) and song.js (the page) make the same song.bin, byte for byte
    fits      the board has room for it: its files (the player + song.bin) in the micro:bit's 20 KB, its memory
              under the tracker's "fits" line (38 KB), counted as the tracker's meter counts them. The examples
              must fit; for an import, whether it fits is saved with its sound (a change is reported)
    sound     the player (single/player/main.py, run on the PC with a pretend micro:bit) plays it once round; a
              fingerprint of every sample (SHA-256) must match the one saved in songs_sound.json. The noise comes
              out the same every time (the player seeds it), so a song sounds the same every run.

When a sound changes on purpose (the player or a song changed), save the new fingerprints:
    python tests/check_songs.py --update        (or python tests/run_tests.py --update)
and the diff of tests/songs_sound.json shows which songs changed. Needs Node.js for the JavaScript.
"""

import hashlib
import json
import os
import random
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(HERE, "..")
TOOLS = os.path.join(TOP, "single", "tools")
TRACKER = os.path.join(TOP, "tracker")
sys.path.insert(0, TOOLS)
random.seed(1)   # check_import makes a little noise when it's loaded: the same every time
import check_import  # noqa: E402 (its hand-made test files)
import check_tracker  # noqa: E402 (runs the player on the PC)
import compile_song  # noqa: E402

SAVED = os.path.join(HERE, "songs_sound.json")

# Import a file as the importer does by itself (the busiest 4 channels, its guesses), and give back the song as text.
IMPORT_JS = """
const [songJs, importJs, path] = process.argv.slice(1);
const Song = require(songJs), Importer = require(importJs), fs = require("fs");
const module_ = Importer.read(new Uint8Array(fs.readFileSync(path)), path);
const picked = Importer.busiest(module_), choices = {};
for (const used of Importer.instrumentsUsed(module_, picked)) {
    const g = Importer.guess(module_, used.number, used.mostNote);
    choices[used.number] = {inst: null, shift: g.shift, drum: g.drum, standin: g.kind};
}
const {song} = Importer.toSong(module_, picked, choices);
process.stdout.write(Song.writeText(song));
"""

# The page's compiler and the tracker's meter: song.bin's bytes, and whether files and memory fit (the numbers are
# read from tracker.js, so this counts as the meter does).
PAGE_JS = """
const [songJs, playerJs, boardJs, trackerJs, songPy] = process.argv.slice(1);
const Song = require(songJs), Player = require(playerJs), fs = require("fs");
const song = Song.readText(fs.readFileSync(songPy, "utf8"), "song.py");
const bin = Song.pack(song);
const page = fs.readFileSync(trackerJs, "utf8");
const number = name => {
    const m = page.match(new RegExp("\\\\b" + name + " = ([0-9* ]+)[,;]"));
    if (!m) throw new Error("tracker.js has no " + name);
    return eval(m[1]);
};
const FILE_SPACE = number("FILE_SPACE"), CHUNK = number("CHUNK"), CHUNK_DATA = number("CHUNK_DATA");
const FITS = number("FITS"), OVERHEAD = number("OVERHEAD");
const js = fs.readFileSync(boardJs, "utf8");
const player = JSON.parse(js.slice(js.indexOf("= ") + 2, js.lastIndexOf(";")));
const chunks = (name, size) => 1 + Math.max(0, Math.ceil((size - (CHUNK - (3 + name.length) - 1)) / CHUNK_DATA));
const files = (chunks("main.py", Buffer.byteLength(player)) + chunks("song.bin", bin.length)) * CHUNK;
const memory = Player.soundBytes(song) + bin.length + OVERHEAD;
console.log(JSON.stringify({bin: Array.from(bin), files, memory, fits: files <= FILE_SPACE && memory <= FITS}));
"""


def node(script, *args):
    done = subprocess.run(["node", "-e", script] + [os.path.abspath(a) for a in args], capture_output=True,
                          text=True, encoding="utf-8")
    if done.returncode:
        raise RuntimeError(done.stderr.strip().splitlines()[-1] if done.stderr.strip() else "node failed")
    return done.stdout


def the_songs(work):
    """Every song: (its name, its text, whether it's an example)."""
    songs = []
    for path in [os.path.join(TOP, "single", "player", "song.py")] + sorted(
            os.path.join(TOP, "single", "songs", f) for f in os.listdir(os.path.join(TOP, "single", "songs"))
            if f.endswith(".py")):
        with open(path, encoding="utf-8") as f:
            songs.append((os.path.relpath(path, TOP).replace("\\", "/"), f.read(), True))
    files = [os.path.join(TOP, "band", "mods", f) for f in sorted(os.listdir(os.path.join(TOP, "band", "mods")))
             if f.endswith(".xm")]
    files += [os.path.join(TRACKER, "mods", f) for f in sorted(os.listdir(os.path.join(TRACKER, "mods")))
              if f.endswith((".mod", ".xm"))]
    for label, make in (("test.mod", check_import.mod_file), ("test.xm", check_import.xm_file)):
        path = os.path.join(work, label)
        with open(path, "wb") as f:
            f.write(make())
        files.append(path)
    for path in files:
        name = os.path.relpath(path, TOP).replace("\\", "/") if path.startswith(os.path.abspath(TOP)) else \
            "check_import's " + os.path.basename(path)
        text = node(IMPORT_JS, os.path.join(TRACKER, "song.js"), os.path.join(TRACKER, "import.js"), path)
        songs.append(("import of " + name, text, False))
    return songs


def check(name, text, folder):
    """One song: what it gives (the facts saved for it), and problems that fail it whatever was saved."""
    os.makedirs(folder)
    song_py = os.path.join(folder, "song.py")
    with open(song_py, "w", encoding="utf-8") as f:
        f.write(text)
    problems = []
    try:
        mine = compile_song.pack(compile_song.read_text(song_py))
    except compile_song.SongError as e:   # a song with a mistake: compile_song says what and where
        return None, ["compile_song.py won't compile it: %s" % e]
    page = json.loads(node(PAGE_JS, os.path.join(TRACKER, "song.js"), os.path.join(TRACKER, "player.js"),
                           os.path.join(TRACKER, "board_player.js"), os.path.join(TRACKER, "tracker.js"), song_py))
    if bytes(page["bin"]) != mine:
        problems.append("song.js makes a different song.bin from compile_song.py")
    with open(os.path.join(folder, "song.bin"), "wb") as f:
        f.write(mine)
    samples = check_tracker.run_player(folder)
    facts = {"song.bin bytes": len(mine), "samples": len(samples),
             "sound": hashlib.sha256(samples).hexdigest()[:32], "fits": page["fits"]}
    return facts, problems


def main():
    update = "--update" in sys.argv
    saved = {}
    if os.path.exists(SAVED):
        with open(SAVED, encoding="utf-8") as f:
            saved = json.load(f)
    now, tried, failed = {}, set(), 0
    with tempfile.TemporaryDirectory() as work:
        for n, (name, text, example) in enumerate(the_songs(work)):
            tried.add(name)
            facts, problems = check(name, text, os.path.join(work, str(n)))
            if facts and example and not facts["fits"]:
                problems.append("an example must fit a board, and this one doesn't")
            if facts:
                now[name] = facts
                if not update:
                    if name not in saved:
                        problems.append("no sound saved for it yet: run with --update")
                    else:
                        for key in facts:
                            if facts[key] != saved[name].get(key):
                                problems.append("its %s has changed: %s, saved %s" % (key, facts[key], saved[name].get(key)))
            failed += bool(problems)
            print("%-48s %s" % (name, "; ".join(problems) if problems else
                                "same (%s samples%s)" % (format(facts["samples"], ","), "" if facts["fits"] else ", doesn't fit")))
    gone = [name for name in saved if name not in tried]
    if update:
        with open(SAVED, "w", encoding="utf-8", newline="\n") as f:
            json.dump(now, f, indent=1, sort_keys=True)
            f.write("\n")
        print("Saved the sound of %d songs in tests/songs_sound.json." % len(now))
        return 1 if failed else 0
    for name in gone:
        print("%-48s saved, but there's no such song now: run with --update" % name)
    if failed or gone:
        print("Some songs aren't as they were (if a change was meant, run: python tests/check_songs.py --update).")
        return 1
    print("Every song compiles the same, fits where it should, and sounds as it did.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
