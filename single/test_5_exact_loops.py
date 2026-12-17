# Techno:bit single, phase 1, test 5: exact loops and a song clock
#
# What tests 2-4 taught us:
#   - A note restarted every step clicks (test 2's "drums").
#   - Loop points made of whole 32-sample frames can't loop most notes cleanly (test 3).
#   - A phase table wobbles in a pattern you can hear (test 4).
#   - And the glitch in all of them: two voices on the same note, half a cycle apart, cancel out.
#
# This test does two new things:
#
# 1. EXACT LOOPS. For each note we find a short run of samples that holds (almost exactly) a whole number
#    of its cycles: A4 is 17.76 samples a cycle, so 71 samples hold 3.999 cycles. That run is the note's
#    loop, kept in a bytearray with 32 extra samples on the end (so a frame never has to wrap round in the
#    middle). Each frame copies the next 32 samples from the loop, and the place we read from moves on
#    32 each frame, wrapping round at the loop's end. Every sample is exactly where it should be.
#
# 2. A SONG CLOCK. We count the samples played since the song began. A note starts at the point in its
#    loop where it would be if it had been playing since the song began. So two voices on the same note
#    are always exactly in step, and add up instead of cancelling.
#
# First, some quick checks (printed). Then two parts, the LEDs show which:
#   1: the 4 bars of Korobeiniki, twice
#   2: B4, D5 and F#5 held over a long E3

import gc
import time
from microbit import display
import audio

RATE = 7812.5      # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32         # samples in one AudioFrame (always 32)
LOUD = 60          # how far a voice swings above and below 128 (silence). Two voices: 128 +- 120, no clip
LONGEST = 400      # the longest loop we look for, in samples
GOOD_ENOUGH = 0.003  # a loop this close to a whole number of cycles (0.3% of a cycle) will do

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


def find_loop(freq):
    # Try every loop length from 32 to 400 samples; keep the one closest to a whole number of cycles.
    # Returns [length in samples, cycles in it, how far off (as a fraction of a cycle)].
    period = RATE / freq  # samples in one cycle (A4: 17.76)
    best = [0, 0, 1.0]
    for length in range(FRAME, LONGEST + 1):
        cycles = int(length / period + 0.5)
        if cycles < 1:
            continue
        off = abs(length / period - cycles)
        if off < best[2]:
            best = [length, cycles, off]
            if off < GOOD_ENOUGH:
                break
    return best


def draw_square(freq):
    # A note: [its loop's samples, the loop's length, a memoryview of the samples, how far off].
    length, cycles, off = find_loop(freq)
    samples = bytearray(length + FRAME)
    for i in range(length + FRAME):
        # Sample i is (i x cycles / length) cycles in. The part after the whole cycles, "(i x cycles) %
        # length" out of length, says where in a cycle it is: the first half high, the second half low.
        if (i * cycles) % length * 2 < length:
            samples[i] = 128 + LOUD
        else:
            samples[i] = 128 - LOUD
    return [samples, length, memoryview(samples), off]


def draw_silence():
    samples = bytearray(FRAME * 2)
    for i in range(FRAME * 2):
        samples[i] = 128
    return [samples, FRAME, memoryview(samples), 0]


print("")
print("=== Techno:bit single: test 5 ===")

# --- Quick checks ---
# Can a frame copy from part of a bytearray, through a memoryview? And does it get the right samples?
check = bytearray(100)
for i in range(100):
    check[i] = i
view = memoryview(check)
frame = audio.AudioFrame()
try:
    frame.copyfrom(view[40:72])
    print("copyfrom(memoryview slice) works: samples " + str(frame[0]) + " to " + str(frame[31])
          + " (should be 40 to 71)")
except Exception as e:
    print("copyfrom(memoryview slice) FAILED: " + str(e))

# How much memory does taking a slice use? (Each slice is a small new object, so a little garbage.)
gc.collect()
free = gc.mem_free()
for i in range(100):
    frame.copyfrom(view[i % 60:i % 60 + 32])
print("100 slices used (bytes): " + str(free - gc.mem_free()))

# How long does a clear-out (garbage collection) take? MicroPython does one by itself when memory runs
# low; while it runs, nothing else does.
start = time.ticks_us()
gc.collect()
print("A garbage collection takes (microseconds): " + str(time.ticks_diff(time.ticks_us(), start)))

# --- The tunes ---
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


tune_lead = lead_cells([
    ("E5", 4), ("B4", 2), ("C5", 2), ("D5", 4), ("C5", 2), ("B4", 2),
    ("A4", 4), ("A4", 2), ("C5", 2), ("E5", 4), ("D5", 2), ("C5", 2),
    ("B4", 6), ("C5", 2), ("D5", 4), ("E5", 4),
    ("C5", 4), ("A4", 4), ("A4", 8),
])
tune_bass = bass_bar("E3", "E4") + bass_bar("A3", "A4") + bass_bar("E3", "E4") + bass_bar("A3", "A4")
held_lead = lead_cells([("B4", 16), ("D5", 16), ("F#5", 16)])
held_bass = lead_cells([("E3", 48)])

# --- Draw every note once ---
gc.collect()
free_before = gc.mem_free()
start = time.ticks_ms()
drawn = {".": draw_silence()}
for cell in tune_lead + tune_bass + held_lead + held_bass:
    if cell != "." and cell != "-" and cell not in drawn:
        drawn[cell] = draw_square(frequency(cell))
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Notes drawn: " + str(len(drawn) - 1) + ", in (ms): " + str(took))
print("Memory they use (bytes): " + str(free_before - gc.mem_free()))
print("Free memory now (bytes): " + str(gc.mem_free()))
for name in drawn:
    if name != ".":
        tenths = int(drawn[name][3] * 1000)  # tenths of a percent of a cycle
        print("  " + name + ": a loop of " + str(drawn[name][1]) + " samples, off by "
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


outs = [audio.AudioFrame(), audio.AudioFrame()]  # two output frames, used in turn
bass_frame = audio.AudioFrame()  # the bass is copied in here first: "+=" needs a frame, not a memoryview

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, when it last asked, frames that took over SLOW to make, waits over LONG_WAIT.
stats = [0, 0, 0, 0, 0, 0]
SLOW = 2000
LONG_WAIT = 6500


def song(lead_steps, bass_steps, plays):
    owed = 0
    flip = 0
    clock = 0  # samples played since the song began: the song clock
    lead = drawn["."]
    lead_at = 0  # where in its loop the lead reads next
    bass = drawn["."]
    bass_at = 0
    steps = len(lead_steps)
    play = 0
    while play < plays:
        s = 0
        while s < steps:
            step = lead_steps[s]
            if step[1]:
                lead = step[0]
                lead_at = clock % lead[1]  # where it would be if it had played since the song began
            step = bass_steps[s]
            if step[1]:
                bass = step[0]
                bass_at = clock % bass[1]
            owed = owed + STEP_QUARTERS
            n = owed // FRAME_QUARTERS
            owed = owed - n * FRAME_QUARTERS
            while n > 0:
                t = time.ticks_us()
                if stats[0] > 0:
                    wait = time.ticks_diff(t, stats[3])
                    stats[2] = max(stats[2], wait)
                    if wait > LONG_WAIT:
                        stats[5] = stats[5] + 1
                stats[3] = t
                out = outs[flip]
                flip = 1 - flip
                out.copyfrom(lead[2][lead_at:lead_at + FRAME])
                bass_frame.copyfrom(bass[2][bass_at:bass_at + FRAME])
                out += bass_frame
                # Move each voice on 32 samples, wrapping round at its loop's end.
                lead_at = lead_at + FRAME
                if lead_at >= lead[1]:
                    lead_at = lead_at - lead[1]
                bass_at = bass_at + FRAME
                if bass_at >= bass[1]:
                    bass_at = bass_at - bass[1]
                clock = clock + FRAME
                n = n - 1
                stats[0] = stats[0] + 1
                made = time.ticks_diff(time.ticks_us(), t)
                stats[1] = max(stats[1], made)
                if made > SLOW:
                    stats[4] = stats[4] + 1
                yield out
            s = s + 1
        play = play + 1


def play_part(label, title, lead_steps, bass_steps, plays):
    for i in range(6):
        stats[i] = 0
    gc.collect()
    display.show(label)
    start = time.ticks_ms()
    audio.play(song(lead_steps, bass_steps, plays), wait=True)
    took = time.ticks_diff(time.ticks_ms(), start)
    display.clear()
    print("--- " + label + ": " + title + " ---")
    print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
    print("Longest time making one frame (microseconds): " + str(stats[1]))
    print("Frames that took over " + str(SLOW) + " microseconds: " + str(stats[4]))
    print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
    print("Waits over " + str(LONG_WAIT) + " microseconds: " + str(stats[5]))
    time.sleep_ms(1000)  # a second's quiet before the next part


play_part("1", "Korobeiniki, exact loops + song clock", steps_for(tune_lead), steps_for(tune_bass), 2)
play_part("2", "B4, D5, F#5 held over E3", steps_for(held_lead), steps_for(held_bass), 1)
print("=== done ===")
display.scroll("done")
