"""
check_band.py - the band version (parked), kept safe: every tune still passes the band's own tools.

    python tests/check_band.py

For each tune in band/mods/ (the master copies), with the band's tools in band/tools/:
  1. check_tune.py finds no problems in it (warnings are allowed: some tunes keep one on purpose)
  2. xm_to_program.py still makes its program in band/programs/ byte for byte, line endings aside
     (manic_miner.py from its own base, for the noise sounds); since every program is made from
     korobeiniki.py's tracker code, this also checks the tracker code is the same in all of them
  3. mock_microbit.py runs the program on a pretend micro:bit, and it plays what the .xm says
Exit code: 0 = all good, 1 = something's wrong.
"""
import os
import subprocess
import sys
import tempfile

BAND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "band"))
BASE = {"manic_miner": "programs/manic_miner.py"}   # tunes that need another program's sounds


def tool(*args):
    """Run one of the band's tools from band/. Returns (worked, what it printed)."""
    done = subprocess.run([sys.executable] + list(args), cwd=BAND, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def check(name):
    """Every check for one tune: a list of what went wrong (empty = all good)."""
    wrong = []
    xm, program = "mods/%s.xm" % name, "programs/%s.py" % name
    ok, said = tool("tools/check_tune.py", xm)
    if not ok:
        wrong.append("check_tune found problems:\n" + said)
    with tempfile.TemporaryDirectory() as folder:
        made = os.path.join(folder, name + ".py")
        ok, said = tool("tools/xm_to_program.py", xm, "--base", BASE.get(name, "programs/korobeiniki.py"),
                        "--out", made)
        if not ok:
            wrong.append("xm_to_program refused:\n" + said)
        else:
            with open(made, "rb") as f, open(os.path.join(BAND, program), "rb") as g:
                # Line endings aside: Windows writes CRLF, git keeps LF, and either way the program is the same
                if f.read().replace(b"\r\n", b"\n") != g.read().replace(b"\r\n", b"\n"):
                    wrong.append("xm_to_program makes a different " + program + " from " + xm)
    ok, said = tool("tools/mock_microbit.py", program, xm)
    if not ok:
        wrong.append("the pretend micro:bit run doesn't match:\n" + said)
    return wrong


def main():
    tunes = sorted(f[:-3] for f in os.listdir(os.path.join(BAND, "mods")) if f.endswith(".xm"))
    bad = 0
    for name in tunes:
        wrong = check(name)
        print("%-16s %s" % (name, "all good" if not wrong else "WRONG"))
        for w in wrong:
            print("    " + w.replace("\n", "\n    "))
        bad += bool(wrong)
    print()
    print("%d of %d tunes all good." % (len(tunes) - bad, len(tunes)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
