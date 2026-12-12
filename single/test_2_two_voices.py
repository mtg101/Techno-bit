# Techno:bit single, phase 1, test 2: two voices playing together
#
# The first test with sound. A lead and a bass play the first 4 bars of Korobeiniki (a traditional
# Russian tune, the "Tetris" one) twice, mixed together on this one micro:bit. Afterwards the board
# prints to the serial console how long things took and whether the speaker ever had to wait.
#
# How it works, in three parts:
#   1. Draw each note once and keep it. A note becomes a list of 25 AudioFrames (25 x 32 = 800 samples,
#      a bit more than one 100 ms step). Every note is a square wave: high for half of each cycle, low
#      for the other half.
#   2. Mix while playing: for every 32-sample frame, copy in the lead's frame, then add (+=) the bass's.
#      Each voice is drawn at less than half the full height, so two added together never clip.
#   3. A generator (a function with "yield") hands audio.play one mixed frame at a time, so the sound
#      never stops between steps.
#
# What to listen for: a steady beat, two clear notes at once, and no clicks or stutters. A tiny
# click where a note goes on into the next step ("-" below) is expected: every step starts its note
# from the beginning of a cycle, wherever the last step left off.

import gc
import time
from microbit import display, Image
import audio

RATE = 7812.5      # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32         # samples in one AudioFrame (always 32)
NOTE_FRAMES = 25   # frames drawn for each note: enough for the longest step
LOUD = 60          # how far a voice swings above and below 128 (silence). Two voices: 128 +- 120, no clip
PLAYS = 2          # how many times to play the pattern

# A step (a 16th note at 150 BPM) lasts 100 ms = 781.25 samples, not a whole number of frames
# (24.4). So we count in quarter-samples: each step adds 3125 (781.25 x 4) to what's owed, and
# plays as many whole frames (128 quarter-samples each) as fit. Most steps get 24 frames, some 25,
# and the tempo never drifts.
STEP_QUARTERS = 3125
FRAME_QUARTERS = 128

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def frequency(name):
    # "A4" -> 440.0, "C#5" -> 554.4. The letters are the note, the last character is the octave.
    note = NOTE_NAMES.index(name[:-1])
    octave = int(name[-1])
    semitones_from_a4 = note - 9 + (octave - 4) * 12
    return 440 * 2 ** (semitones_from_a4 / 12)


def draw_square(freq):
    # A square wave, 800 samples long, cut into 25 frames.
    # "phase" counts how far through a cycle we are: 0 to 65535 is one whole cycle. Each sample moves
    # it on by "step"; the first half of the cycle is high, the second half low.
    step = int(freq * 65536 / RATE + 0.5)
    phase = 0
    frames = []
    for f in range(NOTE_FRAMES):
        frame = audio.AudioFrame()
        for i in range(FRAME):
            if phase < 32768:
                frame[i] = 128 + LOUD
            else:
                frame[i] = 128 - LOUD
            phase = (phase + step) & 65535  # "& 65535" wraps it back to 0 after a whole cycle
        frames.append(frame)
    return frames


def draw_silence():
    frame = audio.AudioFrame()
    for i in range(FRAME):
        frame[i] = 128
    return [frame] * NOTE_FRAMES  # the same silent frame 25 times: it never changes


# --- The tune: 4 bars, 16 steps a bar, 64 steps ---
# A cell is a note ("E5"), "-" (carry on with the note before) or "." (silence).

def lead_cells(notes):
    # (note, length in steps) -> cells. Each note sounds for all but its last step, which is
    # silent, so notes don't run together.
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

print("")
print("=== Techno:bit single: test 2 ===")
print("Steps: lead " + str(len(lead)) + ", bass " + str(len(bass)))

# --- 1. Draw every note once ---
gc.collect()
free_before = gc.mem_free()
start = time.ticks_ms()
drawn = {".": draw_silence()}
for cell in lead + bass:
    if cell != "." and cell != "-" and cell not in drawn:
        drawn[cell] = draw_square(frequency(cell))
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Notes drawn: " + str(len(drawn) - 1))
print("Drawing them took (ms): " + str(took))
print("...so one note took about (ms): " + str(took // (len(drawn) - 1)))
print("Memory they use (bytes): " + str(free_before - gc.mem_free()))
print("Free memory now (bytes): " + str(gc.mem_free()))


def frames_for(cells):
    # Turn cells into each step's list of frames. "-" means the same note as the step before.
    steps = []
    current = drawn["."]
    for cell in cells:
        if cell != "-":
            current = drawn[cell]
        steps.append(current)
    return steps


lead_steps = frames_for(lead)
bass_steps = frames_for(bass)

# --- 2 and 3. Mix while playing, one frame at a time ---
# Two output frames, used in turn, so we never change a frame the speaker might still be reading.
outs = [audio.AudioFrame(), audio.AudioFrame()]

# What we measure while playing (a list, so the generator can change it):
# frames made, the longest time making one frame, the longest wait between the speaker asking for
# one frame and the next, and when it last asked.
stats = [0, 0, 0, 0]


def song():
    owed = 0
    flip = 0
    for play in range(PLAYS):
        for s in range(len(lead_steps)):
            lead_frames = lead_steps[s]
            bass_frames = bass_steps[s]
            owed = owed + STEP_QUARTERS
            n = owed // FRAME_QUARTERS
            owed = owed - n * FRAME_QUARTERS
            for k in range(n):
                t = time.ticks_us()
                if stats[0] > 0:
                    stats[2] = max(stats[2], time.ticks_diff(t, stats[3]))
                stats[3] = t
                out = outs[flip]
                flip = 1 - flip
                out.copyfrom(lead_frames[k])
                out += bass_frames[k]
                stats[0] = stats[0] + 1
                stats[1] = max(stats[1], time.ticks_diff(time.ticks_us(), t))
                yield out


gc.collect()
display.show(Image.MUSIC_QUAVER)
start = time.ticks_ms()
audio.play(song(), wait=True)
took = time.ticks_diff(time.ticks_ms(), start)
display.clear()

expected = PLAYS * len(lead) * 100
print("Frames played: " + str(stats[0]))
print("Playing took (ms): " + str(took) + ", the tune lasts (ms): " + str(expected))
print("Longest time making one frame (microseconds): " + str(stats[1]))
print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
if stats[2] > 2 * 4096:
    print("The speaker had to wait at least once: there may have been a gap.")
else:
    print("No gaps: every frame was ready in time.")
print("Free memory at the end (bytes): " + str(gc.mem_free()))
print("=== done ===")
display.scroll("done")
