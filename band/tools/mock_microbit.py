"""
mock_microbit.py - run a Techno:bit program on a pretend micro:bit, and check it plays what its .xm says.

    python tools/mock_microbit.py programs/canon.py mods/canon.xm
    python tools/mock_microbit.py programs/my_tune.py mods/my_tune.xm

It runs the program's own code (MakeCode Python) on the PC, with pretend versions of the micro:bit's
music, LEDs, radio, buttons and clock, then checks:
  1. the order list (song) is the .xm's order list
  2. every pattern array of every track is the .xm's pattern, cell for cell
  3. playing the whole song, every track makes exactly the sounds the .xm has (one per tone or wave cell)
  4. every tone finds its frequency in the note table, and the LED it lights is on the board
  5. the song takes the right time (32 rows x 200 ms per pattern)
It doesn't test the radio between boards or the buttons: try those on the real micro:bits.

Exit code: 0 = all good, 1 = something's wrong.
"""
import ast
import os
import sys

sys.dont_write_bytecode = True                      # no __pycache__ folder in the repo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xm import read_xm, techno_cell


class Pretend:
    """Anything: an enum value, a type, an object with any attribute."""
    def __init__(self, name="?"):
        self._name = name

    def __getattr__(self, attr):
        return Pretend(f"{self._name}.{attr}")

    def __getitem__(self, key):
        return self

    def __repr__(self):
        return self._name


class Microbit:
    """Pretend micro:bit: records every sound, keeps a clock, lights LEDs."""
    def __init__(self):
        self.clock = 0
        self.sounds = []          # (kind, detail, time): kind "tone" (detail = Hz) or "sound" (an expression)
        self.lit = {}
        self.sent = []

    # the modules the program uses
    def modules(self):
        mb = self

        class music:
            PlaybackMode = Pretend("music.PlaybackMode")
            @staticmethod
            def ring_tone(hz): mb.sounds.append(("tone", hz, mb.clock))
            @staticmethod
            def play(expr, mode=None): mb.sounds.append(("sound", expr, mb.clock))
            @staticmethod
            def create_sound_expression(*args): return ("expression",) + tuple(str(a) for a in args)
            @staticmethod
            def stop_all_sounds(): pass
            @staticmethod
            def set_built_in_speaker_enabled(on): pass
            @staticmethod
            def set_volume(v): pass

        class basic:
            @staticmethod
            def pause(ms): mb.clock += ms
            @staticmethod
            def forever(f): pass
            @staticmethod
            def clear_screen(): mb.lit.clear()
            @staticmethod
            def show_string(s): pass

        class led:
            @staticmethod
            def plot(x, y): mb.lit[(x, y)] = 255
            @staticmethod
            def plot_brightness(x, y, b): mb.lit[(x, y)] = b
            @staticmethod
            def unplot(x, y): mb.lit.pop((x, y), None)
            @staticmethod
            def point(x, y): return (x, y) in mb.lit

        class input:
            @staticmethod
            def running_time(): return mb.clock
            @staticmethod
            def button_is_pressed(b): return False
            @staticmethod
            def on_button_pressed(b, f): pass
            @staticmethod
            def on_logo_event(e, f): pass

        class radio:
            @staticmethod
            def send_string(s): mb.sent.append(s)
            @staticmethod
            def on_received_string(f): pass
            @staticmethod
            def set_group(g): pass
            @staticmethod
            def set_transmit_power(p): pass
            @staticmethod
            def set_frequency_band(b): pass

        return dict(music=music, basic=basic, led=led, input=input, radio=radio)


class MakeCodeToPython(ast.NodeTransformer):
    """MakeCode's text helpers -> plain Python: s.substr(a, n) and list.index_of(x)."""
    def visit_Call(self, node):
        self.generic_visit(node)
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("substr", "index_of"):
            return ast.Call(func=ast.Name(id="_" + node.func.attr, ctx=ast.Load()),
                            args=[node.func.value] + node.args, keywords=[])
        return node


def load(program_path):
    mb = Microbit()
    src = open(program_path, newline="").read().replace("\r\n", "\n")
    tree = ast.fix_missing_locations(MakeCodeToPython().visit(ast.parse(src)))
    env = dict(mb.modules())
    env.update(
        List=Pretend("List"), number=float,
        Button=Pretend("Button"), TouchButtonEvent=Pretend("TouchButtonEvent"), WaveShape=Pretend("WaveShape"),
        SoundExpressionEffect=Pretend("SoundExpressionEffect"), InterpolationCurve=Pretend("InterpolationCurve"),
        convert_to_text=str, parse_float=lambda s: int(float(s)),
        _substr=lambda s, a, n: s[a:a + n],
        _index_of=lambda lst, x: lst.index(x) if x in lst else -1,
    )
    exec(compile(tree, program_path, "exec"), env)
    return mb, env


def test(program_path, xm_path):
    x = read_xm(xm_path)
    mb, d = load(program_path)
    failures = []
    n = len(x["patterns"])

    if list(d["song"]) != x["order"]:
        failures.append("the order list (song) isn't the .xm's order list")
    wrong = [(t, p) for t in range(1, 9) for p in range(n)
             if list(d["song_tracks"][t][p]) != [techno_cell(*x["patterns"][p][r][(t - 1) % x["channels"]][:2])
                                                 for r in range(32)]]
    if wrong:
        failures.append(f"{len(wrong)} pattern arrays differ from the .xm (first: track {wrong[0][0]}, "
                        f"pattern {wrong[0][1]})")

    results = []
    for track in range(9):
        d["current_track"] = track
        mb.sounds.clear()
        start = mb.clock
        for pattern in d["song"]:
            d["current_pattern"] = pattern
            d["play_current_pattern"]()
        made = len(mb.sounds)
        seconds = (mb.clock - start) / 1000
        if track:
            want = sum(techno_cell(*x["patterns"][p][r][(track - 1) % x["channels"]][:2]).startswith(("tone", "wave"))
                       for p in x["order"] for r in range(32))
            if made != want:
                failures.append(f"track {track} made {made} sounds; the .xm has {want}")
        if abs(seconds - len(d["song"]) * 6.4) > 0.01:
            failures.append(f"track {track} took {seconds:.1f} s, not {len(d['song']) * 6.4:.1f} s")
        results.append((track, made, seconds))

    lowest, no_hz, bad_led = None, set(), set()
    for t in range(1, 9):
        for p in range(n):
            for cell in d["song_tracks"][t][p]:
                if cell.startswith("tone"):
                    mb.sounds.clear()
                    d["play_note"](cell)
                    tones = [s for s in mb.sounds if s[0] == "tone"]
                    if not tones:
                        no_hz.add(cell)
                    else:
                        lowest = min(lowest or 99999, tones[0][1])
                    if not all(0 <= x_ < 5 and 0 <= y_ < 5 for x_, y_ in mb.lit):
                        bad_led.add(cell)
    if no_hz:
        failures.append(f"tones with no frequency in the note table: {', '.join(sorted(no_hz))}")
    if bad_led:
        failures.append(f"tones lighting an LED off the board: {', '.join(sorted(bad_led))}")

    print(f"{program_path} with {xm_path}:")
    print(f"  {len(d['song'])} patterns in the song, {len(d['song']) * 6.4 / 60:.1f} minutes; "
          f"sounds per track (0 = conductor): {', '.join(str(m) for _, m, _ in results)}; lowest note {lowest} Hz")
    if failures:
        for f in failures:
            print(f"  FAIL: {f}")
    else:
        print("  all good: the arrays, the order list, every track's sounds and every note match the .xm")
    return not failures


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(0 if test(sys.argv[1], sys.argv[2]) else 1)
