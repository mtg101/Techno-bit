# Techno:bit single, phase 1, test 4: a phase table, for notes held as long as you like
#
# Test 3 tried loop points: a held note loops back to an earlier frame. That works for some notes but
# not others: a frame is always 32 samples, and for a note like B4 (2.02 cycles in a frame) no frame
# starts at the right point in the wave to jump back to.
#
# A PHASE TABLE does it differently. The "phase" is how far through its wave a voice is: 0 at the
# start of a cycle, 65536 back at the start again. Each note is drawn as several frames, each one
# starting at a different phase: one starting at the beginning of the cycle, one a little way in, and
# so on round the cycle (up to 32 of them). While playing, each voice keeps count of its phase: every
# frame, the phase moves on by the same amount, and the player picks the frame that starts nearest
# that phase. So the wave always carries on from where it was: exact pitch, no restarts, no loop
# points, and a note can be held as long as you like.
#
# How many frames a note needs: about one per sample in its cycle, so each frame starts within about
# one sample of the right place. A low note (E3, 47 samples a cycle) gets the most, 32; a high note
# (E5, 12 samples a cycle) only 12.
#
# Three parts (the LEDs show which):
#   1: the 4 bars of Korobeiniki the old way (every step starts its note again: the "drums")
#   2: the same with the phase table: the "drums" should be gone
#   3: the awkward notes from test 3 held long: B4, D5 and F#5 over a held E3. They should be smooth.

import gc
import time
from microbit import display
import audio

RATE = 7812.5      # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32         # samples in one AudioFrame (always 32)
MOST_FRAMES = 32   # the most frames (starting points) drawn for one note
LOUD = 60          # how far a voice swings above and below 128 (silence). Two voices: 128 +- 120, no clip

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


def draw_square(freq):
    # A note's phase table: returns [frames, how far the phase moves in one frame].
    step = int(freq * 65536 / RATE + 0.5)  # how far the phase moves in one sample
    count = int(RATE / freq) + 1           # about one frame per sample in a cycle...
    if count > MOST_FRAMES:
        count = MOST_FRAMES                # ...but no more than 32
    frames = []
    for n in range(count):
        phase = n * 65536 // count  # where in the cycle this frame starts
        frame = audio.AudioFrame()
        for i in range(FRAME):
            if phase < 32768:
                frame[i] = 128 + LOUD  # the first half of the cycle is high...
            else:
                frame[i] = 128 - LOUD  # ...the second half low
            phase = (phase + step) & 65535  # "& 65535" wraps it back to 0 after a whole cycle
        frames.append(frame)
    return [frames, (step * FRAME) & 65535]


def draw_silence():
    frame = audio.AudioFrame()
    for i in range(FRAME):
        frame[i] = 128
    return [[frame], 0]  # one frame, and the phase never moves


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

# Part 3: each awkward note held for 16 steps (1.6 s), over one long E3.
held_lead = lead_cells([("B4", 16), ("D5", 16), ("F#5", 16)])
held_bass = lead_cells([("E3", 48)])

print("")
print("=== Techno:bit single: test 4 ===")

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
        print("  " + name + ": " + str(len(drawn[name][0])) + " frames")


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

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, when it last asked, and how many long waits were written down.
stats = [0, 0, 0, 0, 0]

# Every wait over LONG_WAIT microseconds is written down here (up to 20): which time through the
# pattern, which step, and how long. Made in advance, so writing in it uses no new memory.
LONG_WAIT = 6500
waits = [0] * 60


def song(lead_steps, bass_steps, plays, smooth):
    # smooth = False: the old way, every step starts its note again from the start of a cycle.
    # smooth = True: a held note ("-") carries on from wherever its phase has got to.
    owed = 0
    flip = 0
    lead_frames = drawn["."][0]
    lead_move = 0   # how far the lead's phase moves each frame
    lead_phase = 0  # where in its cycle the lead is
    bass_frames = drawn["."][0]
    bass_move = 0
    bass_phase = 0
    steps = len(lead_steps)
    play = 0
    while play < plays:
        s = 0
        while s < steps:
            step = lead_steps[s]
            if step[1] or not smooth:
                lead_frames = step[0][0]
                lead_move = step[0][1]
                lead_phase = 0
            step = bass_steps[s]
            if step[1] or not smooth:
                bass_frames = step[0][0]
                bass_move = step[0][1]
                bass_phase = 0
            owed = owed + STEP_QUARTERS
            n = owed // FRAME_QUARTERS
            owed = owed - n * FRAME_QUARTERS
            while n > 0:
                t = time.ticks_us()
                if stats[0] > 0:
                    wait = time.ticks_diff(t, stats[3])
                    stats[2] = max(stats[2], wait)
                    if wait > LONG_WAIT and stats[4] < 20:
                        waits[stats[4] * 3] = play
                        waits[stats[4] * 3 + 1] = s
                        waits[stats[4] * 3 + 2] = wait
                        stats[4] = stats[4] + 1
                stats[3] = t
                out = outs[flip]
                flip = 1 - flip
                # Pick each voice's frame: the one that starts nearest its phase. With 12 frames, say,
                # each covers 1/12 of the cycle, so the phase (0-65535) times 12, over 65536, rounded,
                # says which. 12 means "back round to the start", so 0.
                count = len(lead_frames)
                k = (lead_phase * count + 32768) >> 16
                if k == count:
                    k = 0
                out.copyfrom(lead_frames[k])
                count = len(bass_frames)
                k = (bass_phase * count + 32768) >> 16
                if k == count:
                    k = 0
                out += bass_frames[k]
                # Move each voice's phase on by one frame's worth.
                lead_phase = (lead_phase + lead_move) & 65535
                bass_phase = (bass_phase + bass_move) & 65535
                n = n - 1
                stats[0] = stats[0] + 1
                stats[1] = max(stats[1], time.ticks_diff(time.ticks_us(), t))
                yield out
            s = s + 1
        play = play + 1


def play_part(label, title, lead_steps, bass_steps, plays, smooth):
    for i in range(5):
        stats[i] = 0
    gc.collect()
    free = gc.mem_free()
    display.show(label)
    start = time.ticks_ms()
    audio.play(song(lead_steps, bass_steps, plays, smooth), wait=True)
    took = time.ticks_diff(time.ticks_ms(), start)
    used = free - gc.mem_free()
    display.clear()
    print("--- " + label + ": " + title + " ---")
    print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
    print("Longest time making one frame (microseconds): " + str(stats[1]))
    print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
    print("Memory used while playing (bytes): " + str(used))
    print("Waits over " + str(LONG_WAIT) + " microseconds: " + str(stats[4]))
    for i in range(stats[4]):
        s = waits[i * 3 + 1]
        print("  time " + str(waits[i * 3] + 1) + ", step " + str(s) + " (bar " + str(s // 16 + 1)
              + ", step " + str(s % 16) + " of it): " + str(waits[i * 3 + 2]))
    time.sleep_ms(1000)  # a second's quiet before the next part


tune_lead_steps = steps_for(tune_lead)
tune_bass_steps = steps_for(tune_bass)
play_part("1", "the old way (every step starts its note again)", tune_lead_steps, tune_bass_steps, 2, False)
play_part("2", "the phase table", tune_lead_steps, tune_bass_steps, 2, True)
play_part("3", "B4, D5, F#5 held over E3, phase table", steps_for(held_lead), steps_for(held_bass), 1, True)
print("=== done ===")
display.scroll("done")
