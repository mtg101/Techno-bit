# Techno:bit single: the player
#
# Plays a whole tune on one micro:bit V2: four voices mixed together through the built-in speaker.
# The tune is in song.py, written in the Techno:bit song format (docs/song_format.md): a text you can
# read, laid out like a tracker. Put both files on the micro:bit: this one (main.py) and song.py.
#
# Button B stops the song. Otherwise, as in .xm files, it plays to the end of its order list, goes back
# to its "restart" position, and plays on.
#
# How it makes sound (tests 1-6 in the folder above found all this out):
#   - The speaker plays 7,812.5 samples (numbers 0-255) a second, handed over 32 at a time in an
#     AudioFrame. 128 is silence.
#   - A NOTE is an EXACT LOOP: a short run of samples holding (almost exactly) a whole number of the
#     note's cycles. Each frame copies the next 32 samples from it, going round and round.
#   - A DRUM is a ONE-SHOT: its whole sound, drawn once, played through once.
#   - MIXING: each frame, voice 0 is copied in and voices 1-3 are added (+=).
#   - The SONG CLOCK: a note starts where it would be if it had been playing since the song began, so
#     two voices on the same note never cancel each other out.
#
# Version 1: plays notes, note-offs, instruments and the volume column. Effects are read but not played yet.

import gc
import time
import random
from microbit import display, button_b, Image
import audio

RATE = 7812.5        # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32           # samples in one AudioFrame (always 32)
VOICES = 4
LONGEST = 400        # the longest loop we look for, in samples
GOOD_ENOUGH = 0.003  # a loop this close to a whole number of cycles (0.3% of a cycle) will do
LOUDEST = 31         # how far a voice at volume 64 swings above and below 128: four together = 124, no clip
LOOPS = 0            # 0: play until B is pressed. A number: stop after going round the song that many times

FORMAT_VERSION = 1   # the newest song format this player understands

# Note codes, one byte a cell: 0 = nothing new ("..."), 1-96 = the notes C-0 to B-7, 97 = stop ("===").
NOTHING = 0
STOP = 97
NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
NO_VOLUME = 255      # a volume byte meaning "no change" ("...")


def note_code(text):
    # "E-5" -> 53, "..." -> 0, "===" -> 97
    if text == "...":
        return NOTHING
    if text == "===":
        return STOP
    return NOTE_NAMES.index(text[:2]) + int(text[2]) * 12 + 1


def frequency(code):
    # Note code -> Hz. Code 1 (C-0) is MIDI note 12; MIDI note 69 is A4, 440 Hz.
    return 440 * 2 ** ((code + 11 - 69) / 12)


# --- Reading the song ---

song = {"title": "", "by": "", "bpm": 125, "speed": 6, "restart": 0, "order": bytearray(0), "message": []}
instruments = {}  # number -> [name, sound, settings]
patterns = {}     # number -> [rows, notes, instruments, volumes]: each a bytearray, 4 bytes (voices) a row
effects_skipped = [0]


def read_song(filename):
    # Read the text between the triple quotes, a line at a time.
    f = open(filename)
    inside = False
    first = True
    pattern = None
    while True:
        line = f.readline()
        if not line:
            break
        if '"""' in line:
            if inside:
                break
            inside = True
            continue
        if not inside:
            continue
        line = line.strip()
        if line == "" or line[0] == "#":
            continue  # a blank line or a comment
        parts = line.split()
        word = parts[0]
        if first:
            # The first line: TECHNOBIT SONG and the format version.
            if word != "TECHNOBIT" or parts[1] != "SONG":
                raise ValueError("not a Techno:bit song")
            if int(parts[2]) > FORMAT_VERSION:
                raise ValueError("song format " + parts[2] + " is too new for this player")
            first = False
        elif word == "title" or word == "by":
            song[word] = line[len(word) + 1:]
        elif word == "message":
            song["message"].append(line[8:])
        elif word == "bpm" or word == "speed" or word == "restart":
            song[word] = int(parts[1])
        elif word == "order":
            order = bytearray(len(parts) - 1)
            for i in range(len(order)):
                order[i] = int(parts[i + 1])
            song["order"] = order
        elif word == "instrument":
            settings = {}
            for setting in parts[4:]:
                name, value = setting.split("=")
                settings[name] = int(value)
            instruments[int(parts[1])] = [parts[2], parts[3], settings]
        elif word == "pattern":
            rows = 64
            for setting in parts[2:]:
                if setting[:5] == "rows=":
                    rows = int(setting[5:])
            volumes = bytearray(rows * VOICES)
            for i in range(rows * VOICES):
                volumes[i] = NO_VOLUME
            pattern = [rows, bytearray(rows * VOICES), bytearray(rows * VOICES), volumes]
            patterns[int(parts[1])] = pattern
        else:
            # A row: its number, then 4 parts for each voice: note, instrument, volume, effect.
            row = int(word)
            for v in range(VOICES):
                i = row * VOICES + v
                pattern[1][i] = note_code(parts[1 + v * 4])
                if parts[2 + v * 4] != "..":
                    pattern[2][i] = int(parts[2 + v * 4])
                if parts[3 + v * 4] != "...":
                    pattern[3][i] = int(parts[3 + v * 4][1:])
                if parts[4 + v * 4] != "...":
                    effects_skipped[0] = effects_skipped[0] + 1
    f.close()


# --- Drawing the sounds ---
# A sound is a list: [its samples, its length, a memoryview of the samples, True if it loops (a note) or
# False if it plays once (a drum)].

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


def draw_square(freq, loud, duty):
    # A note: an exact loop of a square wave, high for "duty" % of each cycle, with 32 extra samples on
    # the end so a frame never has to wrap round in the middle.
    length, cycles = find_loop(freq)
    samples = bytearray(length + FRAME)
    for i in range(length + FRAME):
        if (i * cycles) % length * 100 < length * duty:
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


def draw_kick(loud):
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
            samples[i] = 128 + int(loud * fade)
        else:
            samples[i] = 128 - int(loud * fade)
        phase = phase + freq / RATE
        if phase >= 1:
            phase = phase - 1
        freq = freq * drop
    return drum


def draw_noise(seconds, loud):
    # Random samples that fade out: a snare (longer) or a hi-hat (shorter).
    drum = one_shot(seconds)
    samples = drum[0]
    count = int(seconds * RATE)
    for i in range(count):
        fade = 1 - i / count
        samples[i] = 128 + int(random.randint(-loud, loud) * fade * fade)
    return drum


def draw_silence():
    samples = bytearray(FRAME * 2)
    for i in range(FRAME * 2):
        samples[i] = 128
    return [samples, FRAME, memoryview(samples), True]


SILENCE = draw_silence()
sounds = {}  # instrument number x 128 + note code -> its sound


def draw_sounds():
    # Which instrument plays which note? Walk through the order list, keeping track of each voice's
    # instrument (a ".." means the voice's last one), and draw each sound that's needed, once.
    needed = []
    current = [0] * VOICES
    for p in song["order"]:
        pattern = patterns[p]
        for i in range(pattern[0] * VOICES):
            v = i % VOICES
            if pattern[2][i]:
                current[v] = pattern[2][i]
            code = pattern[1][i]
            if code != NOTHING and code != STOP and current[v]:
                key = current[v] * 128 + code
                if key not in needed:
                    needed.append(key)
    random.seed(1)  # the noise drums come out the same every time
    drums = {}      # a drum sounds the same on any note: draw it once
    for key in sorted(needed):
        number = key // 128
        name, sound, settings = instruments[number]
        loud = LOUDEST * settings.get("volume", 64) // 64
        if sound == "square":
            sounds[key] = draw_square(frequency(key % 128), loud, settings.get("duty", 50))
        else:
            if number not in drums:
                if sound == "kick":
                    drums[number] = draw_kick(loud)
                elif sound == "snare":
                    drums[number] = draw_noise(0.1, loud)
                elif sound == "hat":
                    drums[number] = draw_noise(0.04, loud)
                else:
                    raise ValueError("unknown sound: " + sound)
            sounds[key] = drums[number]


# --- Playing ---

outs = [audio.AudioFrame(), audio.AudioFrame()]  # two output frames, used in turn
spare = audio.AudioFrame()  # voices 1-3 are copied in here first: "+=" needs a frame, not a memoryview

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, when it last asked, frames that took over SLOW to make, waits over LONG_WAIT.
stats = [0, 0, 0, 0, 0, 0]
SLOW = 2500
LONG_WAIT = 6500


def play():
    # A generator: hands audio.play one mixed frame at a time.
    # A row lasts speed x 2.5 / bpm seconds. In quarter-samples (so it all stays whole numbers):
    # speed x 2.5 / bpm x 7812.5 x 4 = speed x 78125 / bpm. So each row adds speed x 78125 to what's
    # owed, and a frame (32 samples = 128 quarter-samples) pays back bpm x 128 of it.
    row_owes = song["speed"] * 78125
    frame_pays = song["bpm"] * 128
    order = song["order"]
    owed = 0
    flip = 0
    clock = 0                     # samples played since the song began: the song clock
    playing = [SILENCE] * VOICES  # what each voice is playing
    at = [0] * VOICES             # where each voice reads next
    instrument = [0] * VOICES     # each voice's last instrument
    volume = [64] * VOICES        # each voice's volume, 0-64
    scale = [1.0] * VOICES        # the same as a fraction, worked out once a row
    position = 0                  # where we are in the order list
    loops = 0
    extra = spare  # our own name for the spare frame: "extra *= ..." below would hide "spare" otherwise
    while True:
        pattern = patterns[order[position]]
        r = 0
        while r < pattern[0]:
            if button_b.was_pressed():
                return
            # The start of a row: each voice's cell.
            v = 0
            while v < VOICES:
                i = r * VOICES + v
                if pattern[2][i]:
                    instrument[v] = pattern[2][i]
                code = pattern[1][i]
                if code == STOP:
                    playing[v] = SILENCE
                    at[v] = 0
                elif code != NOTHING and instrument[v]:
                    sound = sounds[instrument[v] * 128 + code]
                    playing[v] = sound
                    if sound[3]:
                        at[v] = clock % sound[1]  # a note: where it would be since the song began
                    else:
                        at[v] = 0  # a drum: from its start
                    volume[v] = 64  # a new note starts at its instrument's full volume...
                if pattern[3][i] != NO_VOLUME:
                    volume[v] = pattern[3][i]  # ...unless the volume part says otherwise
                scale[v] = volume[v] / 64
                v = v + 1
            owed = owed + row_owes
            n = owed // frame_pays
            owed = owed - n * frame_pays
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
                # Mix: voice 0 is copied in, voices 1-3 are added. A voice below full volume is
                # turned down first ("*=" moves every sample nearer 128).
                v = 0
                while v < VOICES:
                    sound = playing[v]
                    a = at[v]
                    if v == 0:
                        out.copyfrom(sound[2][a:a + FRAME])
                        if volume[0] < 64:
                            out *= scale[0]
                    else:
                        extra.copyfrom(sound[2][a:a + FRAME])
                        if volume[v] < 64:
                            extra *= scale[v]
                        out += extra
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
            r = r + 1
        position = position + 1
        if position >= len(order):
            # The end of the order list: back to the restart position, as in .xm files.
            position = song["restart"]
            loops = loops + 1
            if LOOPS and loops >= LOOPS:
                return


# --- Start ---

print("")
print("=== Techno:bit single: the player ===")
gc.collect()
free_before = gc.mem_free()
start = time.ticks_ms()
read_song("song.py")
print("Song: " + song["title"] + ("  by " + song["by"] if song["by"] else ""))
for line in song["message"]:
    print("  " + line)
print("bpm " + str(song["bpm"]) + ", speed " + str(song["speed"]) + "; " + str(len(patterns))
      + " patterns, " + str(len(song["order"])) + " in the order list, " + str(len(instruments)) + " instruments")
if effects_skipped[0]:
    print("Effects not played yet (version 1): " + str(effects_skipped[0]))
draw_sounds()
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Read and drew " + str(len(sounds)) + " sounds in (ms): " + str(took))
print("Memory used by the song and its sounds (bytes): " + str(free_before - gc.mem_free()))
print("Free memory (bytes): " + str(gc.mem_free()))

button_b.was_pressed()  # forget any press from before the song started
display.show(Image.MUSIC_QUAVER)
start = time.ticks_ms()
audio.play(play(), wait=True)
took = time.ticks_diff(time.ticks_ms(), start)
display.clear()
print("--- stopped ---")
print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
print("Longest time making one frame (microseconds): " + str(stats[1]))
print("Frames that took over " + str(SLOW) + " microseconds: " + str(stats[4]))
print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
print("Waits over " + str(LONG_WAIT) + " microseconds: " + str(stats[5]))
