# Techno:bit single, phase 1, test 6: four voices, with drums
#
# Test 5 played two voices cleanly with EXACT LOOPS (each note keeps a short run of samples holding a whole
# number of its cycles) and a SONG CLOCK (each note starts where it would be if it had been playing since
# the song began). This test adds two more voices:
#
#   voice 0: the lead (the Korobeiniki melody)
#   voice 1: the bass (pumping octaves)
#   voice 2: harmony (short chord stabs on the off-beats)
#   voice 3: drums (kick, snare and hi-hat)
#
# Drums don't repeat like a note, so a drum is a ONE-SHOT: its whole sound is drawn once at the start, and
# when it's played it goes through once and then falls silent. The kick is a square wave whose pitch drops
# fast as it fades; the snare and the hat are noise (random samples) that fades, the hat much shorter.
#
# Each voice is quieter than in test 5, so that all four added together still fit (128 +- 124).
# The LEDs show "4" while it plays the 4 bars twice.

import gc
import time
import random
from microbit import display
import audio

RATE = 7812.5      # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32         # samples in one AudioFrame (always 32)
VOICES = 4
LONGEST = 400      # the longest loop we look for, in samples
GOOD_ENOUGH = 0.003  # a loop this close to a whole number of cycles (0.3% of a cycle) will do

# How far each voice swings above and below 128 (silence). Together: 124, so four never clip.
LEAD_LOUD = 38
BASS_LOUD = 38
HARMONY_LOUD = 20
DRUM_LOUD = 28

# Step length in quarter-samples (781.25 samples x 4), and a frame's (32 x 4): see test 2.
STEP_QUARTERS = 3125
FRAME_QUARTERS = 128

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

# A sound is a list: [its samples, its length, a memoryview of the samples, True if it loops (a note) or
# False if it plays once (a drum)].


def frequency(name):
    # "A4" -> 440.0, "C#5" -> 554.4. The letters are the note, the last character is the octave.
    note = NOTE_NAMES.index(name[:-1])
    octave = int(name[-1])
    semitones_from_a4 = note - 9 + (octave - 4) * 12
    return 440 * 2 ** (semitones_from_a4 / 12)


def find_loop(freq):
    # The loop length (32-400 samples) closest to a whole number of cycles: [length, cycles].
    period = RATE / freq
    best = [0, 0]
    best_off = 1.0
    for length in range(FRAME, LONGEST + 1):
        cycles = int(length / period + 0.5)
        if cycles < 1:
            continue
        off = abs(length / period - cycles)
        if off < best_off:
            best = [length, cycles]
            best_off = off
            if off < GOOD_ENOUGH:
                break
    return best


def draw_square(freq, loud):
    # A note: an exact loop of a square wave, with 32 extra samples on the end (see test 5).
    length, cycles = find_loop(freq)
    samples = bytearray(length + FRAME)
    for i in range(length + FRAME):
        if (i * cycles) % length * 2 < length:
            samples[i] = 128 + loud
        else:
            samples[i] = 128 - loud
    return [samples, length, memoryview(samples), True]


def one_shot(seconds):
    # An empty one-shot drum, long enough for "seconds", rounded up to whole frames.
    frames = int(seconds * RATE / FRAME) + 1
    samples = bytearray(frames * FRAME + FRAME)
    for i in range(len(samples)):
        samples[i] = 128
    return [samples, frames * FRAME, memoryview(samples), False]


def draw_kick():
    # A square wave whose pitch falls from 180 Hz to 45 Hz, fading out, over 0.12 seconds.
    drum = one_shot(0.12)
    samples = drum[0]
    count = int(0.12 * RATE)
    freq = 180.0
    drop = (45 / 180) ** (1 / count)  # multiply the pitch by this every sample
    phase = 0.0
    for i in range(count):
        fade = 1 - i / count
        if phase < 0.5:
            samples[i] = 128 + int(DRUM_LOUD * fade)
        else:
            samples[i] = 128 - int(DRUM_LOUD * fade)
        phase = phase + freq / RATE
        if phase >= 1:
            phase = phase - 1
        freq = freq * drop
    return drum


def draw_noise(seconds):
    # Random samples that fade out: a snare (longer) or a hi-hat (shorter).
    drum = one_shot(seconds)
    samples = drum[0]
    count = int(seconds * RATE)
    for i in range(count):
        fade = 1 - i / count
        samples[i] = 128 + int(random.randint(-DRUM_LOUD, DRUM_LOUD) * fade * fade)
    return drum


def draw_silence():
    samples = bytearray(FRAME * 2)
    for i in range(FRAME * 2):
        samples[i] = 128
    return [samples, FRAME, memoryview(samples), True]


# --- The tune: 4 bars, 16 steps a bar ---
# A cell is a note or drum name, "-" (carry on with what's playing) or "." (silence).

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
    # Pumping octave bass: low, rest, high, rest, four times.
    return [low, ".", high, "."] * 4


def stab_bar(note):
    # Harmony: a one-step stab on each off-beat (steps 2, 6, 10, 14).
    return [".", ".", note, "."] * 4


# Drums: kick on every beat, snare on beats 2 and 4, hats on the off-beats, an extra hat at the end.
DRUM_BAR = ["kick", "-", "hat", "-", "snare", "-", "hat", "-",
            "kick", "-", "hat", "-", "snare", "-", "hat", "hat"]

lead = lead_cells([
    ("E5", 4), ("B4", 2), ("C5", 2), ("D5", 4), ("C5", 2), ("B4", 2),
    ("A4", 4), ("A4", 2), ("C5", 2), ("E5", 4), ("D5", 2), ("C5", 2),
    ("B4", 6), ("C5", 2), ("D5", 4), ("E5", 4),
    ("C5", 4), ("A4", 4), ("A4", 8),
])
bass = bass_bar("E3", "E4") + bass_bar("A3", "A4") + bass_bar("E3", "E4") + bass_bar("A3", "A4")
harmony = stab_bar("G4") + stab_bar("E4") + stab_bar("G#4") + stab_bar("E4")
drums = DRUM_BAR * 4
tracks = [lead, bass, harmony, drums]
louds = [LEAD_LOUD, BASS_LOUD, HARMONY_LOUD, 0]

print("")
print("=== Techno:bit single: test 6 ===")

# --- Draw every sound once ---
gc.collect()
free_before = gc.mem_free()
start = time.ticks_ms()
SILENCE = draw_silence()
sounds = {
    "kick": draw_kick(),
    "snare": draw_noise(0.1),
    "hat": draw_noise(0.04),
}
for v in range(VOICES - 1):  # the three voices that play notes
    for cell in tracks[v]:
        name = str(v) + cell  # the same note at a different loudness is a different sound
        if cell != "." and cell != "-" and name not in sounds:
            sounds[name] = draw_square(frequency(cell), louds[v])
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Sounds drawn: " + str(len(sounds)) + ", in (ms): " + str(took))
print("Memory they use (bytes): " + str(free_before - gc.mem_free()))
print("Free memory now (bytes): " + str(gc.mem_free()))


def steps_for(v):
    # Each step of voice v: [the sound, True if it starts here]. "-" carries on what's playing.
    steps = []
    current = SILENCE
    for cell in tracks[v]:
        if cell == "-":
            steps.append([current, False])
        else:
            if cell == ".":
                current = SILENCE
            elif v == VOICES - 1:
                current = sounds[cell]  # a drum
            else:
                current = sounds[str(v) + cell]
            steps.append([current, True])
    return steps


voice_steps = [steps_for(v) for v in range(VOICES)]

outs = [audio.AudioFrame(), audio.AudioFrame()]  # two output frames, used in turn
spare = audio.AudioFrame()  # voices 1-3 are copied in here first: "+=" needs a frame, not a memoryview

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, when it last asked, frames that took over SLOW to make, waits over LONG_WAIT.
stats = [0, 0, 0, 0, 0, 0]
SLOW = 2500
LONG_WAIT = 6500


def song(plays):
    owed = 0
    flip = 0
    clock = 0  # samples played since the song began: the song clock
    playing = [SILENCE] * VOICES  # what each voice is playing
    at = [0] * VOICES             # where each voice reads next
    steps = len(lead)
    play = 0
    while play < plays:
        s = 0
        while s < steps:
            # The start of a step: any voice with something new starts it.
            v = 0
            while v < VOICES:
                step = voice_steps[v][s]
                if step[1]:
                    playing[v] = step[0]
                    if step[0][3]:
                        at[v] = clock % step[0][1]  # a note: where it would be since the song began
                    else:
                        at[v] = 0  # a drum: from its start
                v = v + 1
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
                # Mix: voice 0 is copied in, voices 1-3 are added.
                v = 0
                while v < VOICES:
                    sound = playing[v]
                    a = at[v]
                    if v == 0:
                        out.copyfrom(sound[2][a:a + FRAME])
                    else:
                        spare.copyfrom(sound[2][a:a + FRAME])
                        out += spare
                    a = a + FRAME
                    if a >= sound[1]:
                        if sound[3]:
                            a = a - sound[1]  # a note: round its loop again
                        else:
                            playing[v] = SILENCE  # a drum: finished
                            a = 0
                    at[v] = a
                    v = v + 1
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


gc.collect()
display.show("4")
start = time.ticks_ms()
audio.play(song(2), wait=True)
took = time.ticks_diff(time.ticks_ms(), start)
display.clear()
print("--- 4 voices: Korobeiniki twice ---")
print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
print("Longest time making one frame (microseconds): " + str(stats[1]))
print("Frames that took over " + str(SLOW) + " microseconds: " + str(stats[4]))
print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
print("Waits over " + str(LONG_WAIT) + " microseconds: " + str(stats[5]))
print("=== done ===")
display.scroll("done")
