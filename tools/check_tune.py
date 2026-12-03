"""
check_tune.py - check a Techno:bit .xm tune against the rules, before turning it into a program.

    python tools/check_tune.py mods/canon.xm
    python tools/check_tune.py mods/arirang.xm --all               (list every warning, not just the first few)

PROBLEMS (must fix - the micro:bit can't play it):
  - not 4 or 8 channels; a pattern that isn't 32 rows; an order list naming a pattern that doesn't exist
  - a cell that isn't a Techno:bit cell: a note with no instrument, an instrument with no note, an unknown
    instrument, a pitched wave on a note it doesn't have, a tone outside C-3 to B-6
  - a volume or an effect (the micro:bit has neither)
  - a tone below E-4 on track 1 or 3 (the lead and the voice lane: too low for the little speaker)

WARNINGS (sounds wrong, or wastes memory - worth a look):
  - two tones a semitone apart sounding together, on different boards (they "rub")
  - the same drum on the same row on two tracks (doubled drums: nothing gained, one board wasted)
  - the same tone on two rows in a row on one track (on a micro:bit they run together into one long note:
    leave a gap, or hand the repeat to another board)
  - a pattern the order list never plays (it still costs memory)
  - speed/tempo not 12/150 (the micro:bits always play 200 ms rows)

Exit code: 0 = no problems (warnings allowed), 1 = problems.
"""
import os
import sys

sys.dont_write_bytecode = True                      # no __pycache__ folder in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xm import read_xm, techno_cell, note_name, NOTE_OFF, TOP_TRACKS_LOWEST


def check(path, show=8):
    x = read_xm(path)
    problems, warnings = [], {}

    def warn(kind, where):
        warnings.setdefault(kind, []).append(where)

    if x["channels"] not in (4, 8):
        problems.append(f"the tune has {x['channels']} channels: it needs 4 or 8")
    if (x["speed"], x["tempo"]) != (12, 150):
        warn("speed/tempo not 12/150", f"speed {x['speed']}, tempo {x['tempo']}")
    for k, p in enumerate(x["order"]):
        if p >= len(x["patterns"]):
            problems.append(f"order position {k} plays pattern {p}, which doesn't exist")
    for p in range(len(x["patterns"])):
        if p not in x["order"]:
            warn("pattern never played (it still costs memory)", f"pattern {p}")

    for p, grid in enumerate(x["patterns"]):
        if len(grid) != 32:
            problems.append(f"pattern {p} has {len(grid)} rows: every pattern needs 32")
        sounding = [None] * x["channels"]          # the tone each channel is holding (None = silent / a drum)
        for r, row in enumerate(grid):
            for c, (note, inst, vol, fx, fxp) in enumerate(row):
                where = f"pattern {p}, row {r}, track {c + 1}"
                cell = techno_cell(note, inst)
                if cell is None:
                    what = f"note {note_name(note)} " if 0 < note < NOTE_OFF else ""
                    problems.append(f"{where}: {what}instrument {inst} isn't a Techno:bit cell")
                if vol or fx or fxp:
                    problems.append(f"{where}: volume or effect used (the micro:bit has neither)")
                if inst == 1 and c in (0, 2) and 0 < note < TOP_TRACKS_LOWEST:
                    problems.append(f"{where}: {note_name(note)} is below E-4 (too low for track {c + 1})")
                # repeated tone, back to back on one track
                if inst == 1 and r > 0 and row[c][:2] == grid[r - 1][c][:2]:
                    warn("the same note twice in a row on one track (runs together)", f"{where}: {note_name(note)}")
                # what the channel is sounding now
                if inst == 1 and note != NOTE_OFF:
                    sounding[c] = note
                elif note == NOTE_OFF or inst >= 2:
                    sounding[c] = None
            # rubs: any two boards' tones a semitone apart
            for a in range(len(sounding)):
                for b in range(a + 1, len(sounding)):
                    if sounding[a] and sounding[b] and (sounding[a] - sounding[b]) % 12 in (1, 11):
                        warn("tones a semitone apart (rub)", f"pattern {p}, row {r}: track {a + 1} "
                             f"{note_name(sounding[a])} / track {b + 1} {note_name(sounding[b])}")
            # doubled drums
            drums = [(note, inst) for note, inst, *_ in row if inst >= 2]
            for d in set(drums):
                if drums.count(d) > 1:
                    warn("the same drum on two tracks on one row", f"pattern {p}, row {r}: "
                         f"{techno_cell(*d)} x{drums.count(d)}")

    print(f"{path}: {x['channels']} tracks, {len(x['patterns'])} patterns, song of {len(x['order'])} "
          f"({len(x['order']) * 6.4 / 60:.1f} minutes)")
    for kind, items in warnings.items():
        print(f"  warning: {kind}: {len(items)}")
        for w in items[:show]:
            print(f"      {w}")
        if len(items) > show:
            print(f"      ... and {len(items) - show} more")
    if problems:
        print(f"  {len(problems)} PROBLEM(S) to fix:")
        for pr in problems[:max(show, 40)]:
            print(f"    - {pr}")
    else:
        print("  no problems" + ("" if warnings else ", no warnings"))
    return not problems


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(2)
    ok = all([check(a, show=10 ** 6 if "--all" in sys.argv else 8) for a in args])
    sys.exit(0 if ok else 1)
