"""Techno:bit's tests: one command runs them all.

    python tests/run_tests.py            everything (a few minutes)
    python tests/run_tests.py --quick    skips the slow tests
    python tests/run_tests.py oled       only the tests whose name has "oled" in it
    python tests/run_tests.py --update   saves what the tests in tests/ compare against (the songs' sounds), after
                                         a change made on purpose

Run it from anywhere in the project. Each test is a program: it passes if it finishes with exit code 0, and fails
otherwise (or if it takes too long). For each test this prints PASS or FAIL and how long it took; for a failure, the
end of what the test printed, so you can see what went wrong. At the end: a summary, and the exit code is 1 if
anything failed (GitHub Actions uses that to show a red cross).

Adding a test: add a line to TESTS below. Every test in the list has:
    name     a short name, shown in the results
    folder   where it runs, from the project's top folder
    command  the program and its arguments ("python" means the Python running this script)
    slow     True for the slow ones (--quick skips them)
    about    what it checks, in a few words

Some tests need Node.js (https://nodejs.org) as well as Python: the ones that run the tracker page's JavaScript.
"""

import os
import subprocess
import sys
import time

TOP = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))   # the project's top folder

TESTS = [
    # name, folder, command, slow, about
    ("songs", "tests", ["python", "check_songs.py"], True,
     "every song (examples and imports) compiles the same in Python and JavaScript, fits, sounds as saved"),
    ("song errors", "tests", ["python", "check_song_errors.py"], False,
     "27 songs with a mistake: compile_song.py and song.js give the right message, on the right line"),
    ("editor copy", "single", ["python", "tools/make_editor_copy.py", "--check"], False,
     "player/editor/, song.bin and the tracker's board copies are up to date"),
    ("import", "single", ["python", "tools/check_import.py"], False,
     "the tracker's .mod/.xm import (import.js): the band's tunes and test files"),
    ("tracker", "single", ["python", "tools/check_tracker.py"], True,
     "the tracker's song.js and player.js make the same bytes and sound as compile_song.py and main.py"),
    ("oled", "single", ["python", "tools/check_oled.py"], True,
     "the tracker's pretend OLED screen draws what oled.py draws"),
    ("strip", "single", ["python", "tools/check_strip.py"], True,
     "the tracker's pretend LED strip lights what strip.py lights"),
    ("band", "tests", ["python", "check_band.py"], False,
     "the band's 6 tunes: check_tune finds no problems, xm_to_program makes each program byte for byte, the pretend micro:bit matches"),
    ("page", "tests", ["node", "page_tests.js", "--skip", "tour"], True,
     "the tracker page in a hidden, muted Chrome: keys, boxes, save, share, .hex, extras, phone, Beat maker"),
    ("tour", "tests", ["node", "page_tests.js", "tour"], True,
     "the tracker page's Show me (Tracker and Beat maker) runs to the end and gives your song back"),
]

TIME_LIMIT = 600   # seconds: a test that takes longer than this has hung, and fails
SHOW_LINES = 30    # for a failure: how many of its last lines to show


def run(name, folder, command, about):
    """Run one test. Returns (passed, seconds, what it printed)."""
    if command[0] == "python":
        command = [sys.executable] + command[1:]   # the same Python as this script
    if folder == "tests" and command[1].endswith(".py") and "--update" in sys.argv:
        command = command + ["--update"]           # our own tests save what they compare against
    start = time.time()
    try:
        done = subprocess.run(command, cwd=os.path.join(TOP, folder), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=TIME_LIMIT)
        passed, output = done.returncode == 0, done.stdout + done.stderr
    except subprocess.TimeoutExpired:
        passed, output = False, "It took longer than %d seconds: stopped." % TIME_LIMIT
    except OSError as e:   # the program isn't there (Node.js not installed, say)
        passed, output = False, "Couldn't run it: %s" % e
    return passed, time.time() - start, output


def main():
    quick = "--quick" in sys.argv
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    chosen = [t for t in TESTS if (not quick or not t[3]) and (not words or any(w in t[0] for w in words))]
    if not chosen:
        print("No tests match: the tests are " + ", ".join(t[0] for t in TESTS))
        return 1
    skipped = len(TESTS) - len(chosen)
    print("Techno:bit tests: %d to run%s" % (len(chosen), " (%d skipped)" % skipped if skipped else ""))
    print()
    failed = []
    began = time.time()
    for name, folder, command, slow, about in chosen:
        print("  %-13s" % name, end="", flush=True)   # the name first, so you can see what's running
        passed, seconds, output = run(name, folder, command, about)
        print("%s %4.0f s   %s" % ("PASS" if passed else "FAIL", seconds, about))
        if not passed:
            failed.append(name)
            lines = output.rstrip().splitlines()[-SHOW_LINES:]
            print("        " + "\n        ".join(lines))
            print()
    print()
    took = time.time() - began
    if failed:
        print("%d of %d failed: %s  (%.0f s)" % (len(failed), len(chosen), ", ".join(failed), took))
        return 1
    print("All %d passed  (%.0f s)" % (len(chosen), took))
    return 0


if __name__ == "__main__":
    sys.exit(main())
