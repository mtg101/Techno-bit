"""Songs with mistakes: the compilers must say what's wrong, and on which line.

Students see these messages: in the tracker (song.js, the page's compiler) when a song won't compile, and from
tools/compile_song.py. So for each mistake below this checks that:
    - compile_song.py stops with the message expected (it names the line: "song.py, line 9: ...");
    - song.js stops with exactly the same message;
and that the song without any mistake compiles in both.

Each mistake is one change to GOOD, a small song that's right: a line replaced, put in or taken out. Adding a
mistake: add a line to MISTAKES. Needs Node.js for the JavaScript.
"""

import json
import os
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(TOP, "single", "tools"))
import compile_song  # noqa: E402

# A small song with nothing wrong. Its lines are numbered as the compilers count them (line 1 is the comment).
GOOD = '''# a test song
SONG = """
TECHNOBIT SONG 2
title Test
bpm 125
speed 6

instrument 01 lead
  wave square 50
  volume 64 32 | 16 8
instrument 02 drum
  wave noise

order 00 01
restart 00

pattern 00 rows=4
00  C-4 01 v64 ...  ... .. ... ...  ... .. ... ...  C-4 02 ... ...
01  ... .. ... ...  ... .. ... ...  ... .. ... ...  ... .. ... ...
02  E-4 .. ... A04  ... .. ... ...  ... .. ... ...  C-4 02 ... ...
03  === .. ... ...  ... .. ... ...  ... .. ... ...  ... .. ... ...
pattern 01 rows=2
00  G-4 01 ... ...  ... .. ... ...  ... .. ... ...  ... .. ... ...
01  ... .. ... ...  ... .. ... ...  ... .. ... ...  ... .. ... ...
"""
'''

ROW = "  ... .. ... ...  ... .. ... ...  ... .. ... ..."   # the last 3 cells of a row: empty

# The mistakes: (what's wrong, how: (line number, the new line) to replace it, (line, None) to take it out, or
# (line + 0.5, the new line) to put a line in after it; the message expected; and, only where the page's words are
# meant to differ, the page's message).
MISTAKES = [
    ("not a Techno:bit song", (3, "TECHNOBIT TUNE 2"),
     "song.py, line 3: the first line should be TECHNOBIT SONG and a version number"),
    ("a version from the future", (3, "TECHNOBIT SONG 9"),
     "song.py, line 3: song format 9 is too new for this compiler",
     "song.py, line 3: song format 9 is too new for this tracker"),   # the page says "tracker": it is one
    ("bpm too fast", (5, "bpm 999"),
     "song.py, line 5: bpm should be a number from 32 to 255, not '999'"),
    ("speed not a number", (6, "speed fast"),
     "song.py, line 6: speed should be a number from 1 to 31, not 'fast'"),
    ("an instrument with no name", (8, "instrument 01"),
     "song.py, line 8: an instrument line is a number and a name: instrument 01 lead"),
    ("an instrument written twice", (11, "instrument 01 drum"),
     "song.py, line 11: instrument 01 is written twice"),
    ("a wave that doesn't exist", (9, "  wave sine"),
     "song.py, line 9: there's no wave called 'sine': square, triangle, saw, noise, or 2-32 numbers from 0 to 15"),
    ("a square with two duties", (9, "  wave square 50 25"),
     "song.py, line 9: wave square takes one number: the duty"),
    ("a noise with a duty", (12, "  wave noise 50"),
     "song.py, line 12: wave noise takes no numbers"),
    ("a drawn wave with 1 point", (9, "  wave 7"),
     "song.py, line 9: a drawn wave has 2 to 32 numbers, not 1"),
    ("a volume too loud", (10, "  volume 64 99"),
     "song.py, line 10: volume should be a number from 0 to 64, not '99'"),
    ("two | in an envelope", (10, "  volume 64 | 32 | 16"),
     "song.py, line 10: only one | in an envelope"),
    ("nothing after the |", (10, "  volume 64 32 |"),
     "song.py, line 10: a | needs numbers after it"),
    ("an instrument with no wave", (12, None),
     "song.py, line 11: instrument 02 has no wave line"),
    ("a duty line on a noise", (12.5, "  duty 25"),
     "song.py, line 11: instrument 02 has a duty line, but only wave square has a duty"),
    ("no order list", (14, None),
     "song.py: no order list"),
    ("the order plays a pattern that isn't written", (14, "order 00 01 02"),
     "song.py: the order list plays pattern 02, which isn't written"),
    ("restart past the end", (15, "restart 05"),
     "song.py: restart 5 is past the end of the order list"),
    ("a pattern written twice", (23, "pattern 00 rows=2"),
     "song.py, line 23: pattern 00 is written twice"),
    ("a row past the end of the pattern", (22, "04" + "  C-4 01 ... ..." + ROW),
     "song.py, line 22: row 4 is past the end of the pattern (4 rows)"),
    ("rows out of order", (20, "00" + "  E-4 .. ... A04" + ROW),
     "song.py, line 20: row 0 comes after row 1: rows go in order"),
    ("a cell missing a part", (18, "00  C-4 01 v64  ... .. ... ...  ... .. ... ...  C-4 02 ... ..."),
     "song.py, line 18: a row is its number and 4 cells of 4 parts: 16 parts here, not 17"),
    ("a note that doesn't exist", (18, "00  H-4 01 v64 ..." + ROW),
     "song.py, line 18: 'H-4' isn't a note (like C-4 or C#4, C-0 to B-7), ... or ==="),
    ("an instrument that isn't there", (18, "00  C-4 07 v64 ..." + ROW),
     "song.py, line 18: instrument 07 isn't defined (above the patterns)"),
    ("a volume too loud in a cell", (18, "00  C-4 01 v99 ..." + ROW),
     "song.py, line 18: a volume should be a number from 0 to 64, not '99'"),
    ("an effect that isn't one", (20, "02  E-4 .. ... AZ4" + ROW),
     "song.py, line 20: an effect is a character 0-F then two hex digits, not 'AZ4'"),
    ("a word the compiler doesn't know", (6.5, "tempo 120"),
     "song.py, line 7: I don't know what 'tempo' means"),
]


def broken(change):
    """GOOD with one change made."""
    lines = GOOD.split("\n")   # lines[0] is line 1
    at, new = change
    if at != int(at):
        lines.insert(int(at), new)
    elif new is None:
        del lines[at - 1]
    else:
        lines[at - 1] = new
    return "\n".join(lines)


JS = """
const Song = require(process.argv[1]), fs = require("fs");
const songs = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(songs.map(text => {
    try { Song.pack(Song.readText(text, "song.py")); return null; }
    catch (e) { return e instanceof Song.SongError ? e.message : "not a SongError: " + e; }
})));
"""


def python_says(text, work):
    path = os.path.join(work, "song.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    try:
        compile_song.pack(compile_song.read_text(path))
        return None
    except compile_song.SongError as e:
        return str(e)


def main():
    show = "--show" in sys.argv   # just print what each compiler says (to write the expectations)
    texts = [GOOD] + [broken(m[1]) for m in MISTAKES]
    with tempfile.TemporaryDirectory() as work:
        python = [python_says(t, work) for t in texts]
        songs = os.path.join(work, "songs.json")
        with open(songs, "w", encoding="utf-8") as f:
            json.dump(texts, f)
        done = subprocess.run(["node", "-e", JS, os.path.join(TOP, "tracker", "song.js"), songs],
                              capture_output=True, text=True, encoding="utf-8")
        if done.returncode:
            print("song.js couldn't be run: " + done.stderr.strip())
            return 1
        js = json.loads(done.stdout)
    failed = 0
    if python[0] or js[0]:
        print("The song with no mistake doesn't compile: %s / %s" % (python[0], js[0]))
        failed += 1
    for mistake, py, page in zip(MISTAKES, python[1:], js[1:]):
        what, expected = mistake[0], mistake[2]
        expected_page = mistake[3] if len(mistake) > 3 else expected
        if show:
            print("%s\n    python: %s\n    page:   %s" % (what, py, page))
            continue
        problems = []
        if py != expected:
            problems.append("compile_song.py says: %s" % py)
        if page != expected_page:
            problems.append("song.js says: %s" % page)
        failed += bool(problems)
        print("%-46s %s" % (what, "right" if not problems else "WRONG (expected: %s)" % expected))
        for p in problems:
            print("    " + p)
    if show:
        return 0
    if failed:
        print("Some mistakes don't get the right message.")
        return 1
    print("Every mistake gets the right message, on the right line, from both compilers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
