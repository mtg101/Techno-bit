"""
xm_to_program.py - turn a Techno:bit .xm tune into its MakeCode Python program.

    python tools/xm_to_program.py mods/my_tune.xm                            (writes programs/my_tune.py)
    python tools/xm_to_program.py mods/my_tune.xm --base programs/canon.py --out programs/my_tune.py

It takes an existing program as the BASE (default: programs/korobeiniki.py), throws away the base's tune and puts the
tune from the .xm in its place. Everything else - playing notes, the radio, the buttons, the LEDs - is copied
exactly, so every tune keeps the same tracker code. Then: paste the result into MakeCode (Python), switch to
Blocks, download the hex.

What changes (found by name, because MakeCode moves functions around when it exports Python):
  create_track1_patterns() ... create_track8_patterns()   one function per track, making its pattern arrays
  create_patterns()                                       the lists trackN_patterns and song_tracks
  create_song()                                           song, the order list
  the declarations of those variables
With a 4-channel tune, tracks 5-8 play tracks 1-4's arrays ("take away 4").

It refuses (and says why) if the tune breaks the rules (see check_tune.py), or uses a sound or note the base
program can't play - e.g. Manic Miner's noise sounds need --base programs/manic_miner.py.
"""
import argparse
import ast
import os
import re
import sys

sys.dont_write_bytecode = True                      # no __pycache__ folder in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xm import read_xm, techno_cell, note_name, NOTE_OFF

SONG_FUNC = re.compile(r"^create_(track\d_patterns|patterns|song)$")
SONG_VAR = re.compile(r"^(track\d_p\d+|track\d_patterns|song_tracks|song)$")


def tune_cells(x):
    """cells[track][pattern] = the 32 Techno:bit cells. Raises ValueError listing any problems."""
    problems, cells = [], []
    if x["channels"] not in (4, 8):
        problems.append(f"{x['channels']} channels: a tune needs 4 or 8")
    for ch in range(x["channels"]):
        track = []
        for p, grid in enumerate(x["patterns"]):
            if len(grid) != 32:
                problems.append(f"pattern {p} has {len(grid)} rows, not 32")
            column = []
            for r, row in enumerate(grid[:32]):
                note, inst, vol, fx, fxp = row[ch]
                cell = techno_cell(note, inst)
                if cell is None or vol or fx or fxp:
                    problems.append(f"pattern {p}, row {r}, track {ch + 1}: not a Techno:bit cell "
                                    f"(note {note_name(note) if 0 < note < NOTE_OFF else note}, instrument {inst}"
                                    f"{', volume/effect' if vol or fx or fxp else ''})")
                    cell = "-"
                column.append(cell)
            track.append(column)
        cells.append(track)
    if problems:
        raise ValueError("\n  - ".join([f"{len(problems)} problem(s):"] + problems[:40]))
    return cells


def as_list(items):
    return "[" + ",\n        ".join(items) + "]"


def song_code(x, cells):
    """The new song: the functions (as text) and the declarations (as text), in MakeCode's own layout."""
    n, own = len(x["patterns"]), x["channels"]
    names = lambda t: [f"track{t}_p{p:02d}" for p in range(n)]
    funcs = []
    for t in range(1, own + 1):
        f = f"def create_track{t}_patterns():\n    global {', '.join(names(t))}\n"
        for p, name in enumerate(names(t)):
            f += f"    {name} = {as_list(chr(34) + c + chr(34) for c in cells[t - 1][p])}\n"
        funcs.append(f)
    lists = [f"track{t}_patterns" for t in range(9)]
    f = "def create_patterns():\n    global " + ", ".join(lists + ["song_tracks"]) + "\n"
    f += "    create_track_metronome()\n"
    f += "".join(f"    create_track{t}_patterns()\n" for t in range(1, own + 1))
    f += f"    track0_patterns = {as_list(['track_metronome'] * n)}\n"
    for t in range(1, 9):
        source = t if t <= own else t - 4                   # 4 channels: track 5 plays track 1 ...
        f += f"    track{t}_patterns = {as_list(names(source))}\n"
    f += f"    song_tracks = {as_list(lists)}\n"
    funcs.append(f)
    funcs.append(f"def create_song():\n    global song\n    song = {as_list(str(o) for o in x['order'])}\n")
    decls = "".join(f"{v}: List[str] = []\n" for t in range(1, own + 1) for v in names(t))
    decls += "".join(f"{v}: List[List[str]] = []\n" for v in lists)
    decls += "song_tracks: List[List[List[str]]] = []\nsong: List[number] = []\n"
    return "".join(funcs), decls


def base_abilities(base):
    """The wave names and note names the base program can play."""
    waves = set(re.findall(r'"(wave \w+)" == noteName', base))
    m = re.search(r"note_names = \[(.*?)\]", base, re.S)
    notes = set(re.findall(r'"([A-G][-#]\d)"', m.group(1))) if m else set()
    return waves, notes


def convert(xm_path, base_path, out_path):
    x = read_xm(xm_path)
    cells = tune_cells(x)
    base = open(base_path, newline="").read().replace("\r\n", "\n")
    waves, notes = base_abilities(base)
    used = {c for track in cells for column in track for c in column}
    missing = sorted(c for c in used if c.startswith("wave") and c not in waves)
    missing += sorted(c for c in used if c.startswith("tone") and c[5:] not in notes)
    if missing:
        raise ValueError(f"{base_path} can't play: {', '.join(missing)} (try a base program that has them)")

    funcs, decls = song_code(x, cells)
    lines = base.split("\n")
    tree = ast.parse(base)
    remove, first_func, first_decl = set(), None, None
    for node in tree.body:
        name = getattr(node, "name", None) or getattr(getattr(node, "target", None), "id", None)
        if isinstance(node, ast.FunctionDef) and SONG_FUNC.match(node.name):
            first_func = node.lineno - 1 if first_func is None else first_func
        elif isinstance(node, ast.AnnAssign) and name and SONG_VAR.match(name):
            first_decl = node.lineno - 1 if first_decl is None else first_decl
        else:
            continue
        remove.update(range(node.lineno - 1, node.end_lineno))
    out = []
    for i, line in enumerate(lines):
        if i == first_func:
            out.append(funcs.rstrip("\n"))
        if i == first_decl:
            out.append(decls.rstrip("\n"))
        if i not in remove:
            out.append(line)
    code = "\n".join(out)
    ast.parse(code)                                         # still valid Python
    open(out_path, "w", newline="").write(code.replace("\n", "\r\n"))   # Windows line endings, like MakeCode
    print(f"wrote {out_path}: {x['channels']} tracks, {len(x['patterns'])} patterns, song of {len(x['order'])} "
          f"({len(x['order']) * 6.4 / 60:.1f} minutes), from base {os.path.basename(base_path)}")


if __name__ == "__main__":
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description="Turn a Techno:bit .xm tune into a MakeCode Python program.")
    ap.add_argument("xm", help="the tune (.xm)")
    ap.add_argument("--base", default=os.path.join(here, "programs", "korobeiniki.py"),
                    help="the program whose tracker code to use (default: programs/korobeiniki.py)")
    ap.add_argument("--out", help="where to write (default: the tune's name with .py, in programs/)")
    a = ap.parse_args()
    out = a.out or os.path.join(here, "programs", os.path.splitext(os.path.basename(a.xm))[0] + ".py")
    try:
        convert(a.xm, a.base, out)
    except ValueError as e:
        print(f"{a.xm}: {e}")
        sys.exit(1)
