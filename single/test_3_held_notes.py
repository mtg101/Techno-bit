# Techno:bit single, phase 1, test 3: held notes without the click
#
# Test 2 sounded steady, but its long notes "sounded like drums" (Kuro). That's probably a click every
# 100 ms: a held note started its wave again from the beginning of a cycle at every step.
#
# The fix is a LOOP POINT, as tracker instruments and samplers have. A note is still drawn once, as 25
# frames. A held note now carries on through them instead of starting again each step, and when it
# reaches the end of its 25 frames it jumps back to an earlier frame: the one where the wave is at
# (almost) the same point in its cycle as at the end. The jump is too small to hear.
#
# To hear the difference, the same 4 bars of Korobeiniki play twice the OLD way (the LEDs show 1), then
# twice the NEW way (the LEDs show 2). The "drums" should be there in 1 and gone in 2.
#
# Also new: the playing loop uses "while" instead of "for ... in range()", because each range() makes a
# small new object, and a pile of those makes MicroPython stop to tidy its memory (maybe test 2's one
# 7 ms wait). The board prints how much memory playing used: it should now be almost none.

import gc
import time
from microbit import display
import audio

RATE = 7812.5      # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32         # samples in one AudioFrame (always 32)
NOTE_FRAMES = 25   # frames drawn for each note
LOUD = 60          # how far a voice swings above and below 128 (silence). Two voices: 128 +- 120, no clip
PLAYS = 2          # how many times each version plays the pattern
LOOP_MIN = 8       # the shortest loop allowed, in frames (8 x 32 = 256 samples, about 33 ms)

# Step length in quarter-samples (781.25 samples x 4), and a frame's (32 x 4): see test 2.
STEP_QUARTERS = 3125
FRAME_QUARTERS = 128

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def frequency(name):
    # "A4" -> 440.0, "C#5" -> 554.4. The letters are the note, the last character is the octave.
    note = NOTE_NAMES.index(name[:-1])
    octave = int(name[-1])
    semitones_from_a4 = note - 9 + (octave - 4) * 12
    return 440 * 2 ** (semitones_from_a4 / 12)


def phase_gap(a, b):
    # How far apart two points of a cycle are (0 to 65535 is one cycle), going the short way round.
    d = (a - b) & 65535
    if d > 32768:
        d = 65536 - d
    return d


def draw_square(freq):
    # A square wave, 25 frames long, plus its loop point. Returns [frames, loop frame, loop gap].
    # "phase" counts how far through a cycle we are: 0 to 65535 is one whole cycle.
    step = int(freq * 65536 / RATE + 0.5)
    phase = 0
    frames = []
    starts = []  # the phase at the start of each frame
    for f in range(NOTE_FRAMES):
        starts.append(phase)
        frame = audio.AudioFrame()
        for i in range(FRAME):
            if phase < 32768:
                frame[i] = 128 + LOUD
            else:
                frame[i] = 128 - LOUD
            phase = (phase + step) & 65535
        frames.append(frame)
    # "phase" is now where the wave would go on after the last frame. Find the frame that starts
    # closest to that: jumping back to it keeps the wave going smoothly.
    # The loop must be at least LOOP_MIN frames long: a loop of one frame repeats a 4 ms snippet, and
    # its little jump, 244 times a second, which puts the note out of tune.
    loop = 0
    for f in range(NOTE_FRAMES - LOOP_MIN + 1):
        if phase_gap(starts[f], phase) < phase_gap(starts[loop], phase):
            loop = f
    return [frames, loop, phase_gap(starts[loop], phase)]


def draw_silence():
    frame = audio.AudioFrame()
    for i in range(FRAME):
        frame[i] = 128
    return [[frame] * NOTE_FRAMES, 0, 0]


# --- The tune: the same 4 bars as test 2 ---
# A cell is a note ("E5"), "-" (carry on with the note before) or "." (silence).

def lead_cells(notes):
    # (note, length in steps) -> cells: each note sounds for all but its last step, which is silent.
    cells = []
    for note, length in notes:
        cells.append(note)
        for i in range(length - 2):
            cells.append("-")
        cells.append(".")
    return cells


def bass_bar(low, high):
    # One bar of pumping octave bass: low, rest, high, rest, four times.
    return [low, ".", high, "."] * 4


lead = lead_cells([
    ("E5", 4), ("B4", 2), ("C5", 2), ("D5", 4), ("C5", 2), ("B4", 2),
    ("A4", 4), ("A4", 2), ("C5", 2), ("E5", 4), ("D5", 2), ("C5", 2),
    ("B4", 6), ("C5", 2), ("D5", 4), ("E5", 4),
    ("C5", 4), ("A4", 4), ("A4", 8),
])
bass = bass_bar("E3", "E4") + bass_bar("A3", "A4") + bass_bar("E3", "E4") + bass_bar("A3", "A4")
STEPS = len(lead)

print("")
print("=== Techno:bit single: test 3 ===")

# --- Draw every note once, with its loop point ---
gc.collect()
free_before = gc.mem_free()
start = time.ticks_ms()
drawn = {".": draw_silence()}
for cell in lead + bass:
    if cell != "." and cell != "-" and cell not in drawn:
        drawn[cell] = draw_square(frequency(cell))
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Notes drawn: " + str(len(drawn) - 1) + ", in (ms): " + str(took))
print("Memory they use (bytes): " + str(free_before - gc.mem_free()))
for name in drawn:
    if name != ".":
        loop = drawn[name][1]
        tenths = drawn[name][2] * 1000 // 65536  # the gap in tenths of a percent of a cycle
        print("  " + name + " loops back to frame " + str(loop) + " (a loop of "
              + str(NOTE_FRAMES - loop) + " frames), off by "
              + str(tenths // 10) + "." + str(tenths % 10) + "% of a cycle")


def steps_for(cells):
    # Each step: [the note's drawing, True if the note starts here]. "-" carries on the note before.
    steps = []
    current = drawn["."]
    for cell in cells:
        if cell == "-":
            steps.append([current, False])
        else:
            current = drawn[cell]
            steps.append([current, True])
    return steps


lead_steps = steps_for(lead)
bass_steps = steps_for(bass)

outs = [audio.AudioFrame(), audio.AudioFrame()]  # two output frames, used in turn

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, and when it last asked.
stats = [0, 0, 0, 0]


def song(smooth):
    # smooth = False: the old way, every step starts its note again from frame 0.
    # smooth = True: a held note ("-") carries on from where it was, looping back at its loop point.
    owed = 0
    flip = 0
    lead_frames = drawn["."][0]
    lead_loop = 0
    lead_k = 0  # which of the note's frames is next
    bass_frames = drawn["."][0]
    bass_loop = 0
    bass_k = 0
    play = 0
    while play < PLAYS:
        s = 0
        while s < STEPS:
            step = lead_steps[s]
            if step[1] or not smooth:
                lead_frames = step[0][0]
                lead_loop = step[0][1]
                lead_k = 0
            step = bass_steps[s]
            if step[1] or not smooth:
                bass_frames = step[0][0]
                bass_loop = step[0][1]
                bass_k = 0
            owed = owed + STEP_QUARTERS
            n = owed // FRAME_QUARTERS
            owed = owed - n * FRAME_QUARTERS
            while n > 0:
                t = time.ticks_us()
                if stats[0] > 0:
                    stats[2] = max(stats[2], time.ticks_diff(t, stats[3]))
                stats[3] = t
                out = outs[flip]
                flip = 1 - flip
                out.copyfrom(lead_frames[lead_k])
                out += bass_frames[bass_k]
                lead_k = lead_k + 1
                if lead_k == NOTE_FRAMES:
                    lead_k = lead_loop
                bass_k = bass_k + 1
                if bass_k == NOTE_FRAMES:
                    bass_k = bass_loop
                n = n - 1
                stats[0] = stats[0] + 1
                stats[1] = max(stats[1], time.ticks_diff(time.ticks_us(), t))
                yield out
            s = s + 1
        play = play + 1


def play_version(smooth, label):
    for i in range(4):
        stats[i] = 0
    gc.collect()
    free = gc.mem_free()
    display.show(label)
    start = time.ticks_ms()
    audio.play(song(smooth), wait=True)
    took = time.ticks_diff(time.ticks_ms(), start)
    used = free - gc.mem_free()
    display.clear()
    if smooth:
        print("--- 2: the new way (held notes carry on, loop points) ---")
    else:
        print("--- 1: the old way (every step starts its note again) ---")
    print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
    print("Longest time making one frame (microseconds): " + str(stats[1]))
    print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
    print("Memory used while playing (bytes): " + str(used))


play_version(False, "1")
time.sleep_ms(1000)  # a second's quiet between the two
play_version(True, "2")
print("=== done ===")
display.scroll("done")
