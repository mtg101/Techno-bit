# Techno:bit single: the player
#
# Plays a whole tune on one micro:bit V2: four voices mixed together through the built-in speaker.
# The tune is written in song.py, in the Techno:bit song format (docs/song_format.md): a text you can read,
# laid out like a tracker. tools/compile_song.py packs it into song.bin, small enough for the micro:bit.
# Put both files on the micro:bit: this one (main.py) and song.bin.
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
# Plays notes, note-offs, instruments, the volume column, and these effects: 0xy arpeggio, Axy volume slide,
# Bxx jump, Cxx set volume, Dxx pattern break, Fxx speed or bpm, ECx note cut, EDx note delay. Other effects
# are read but not played yet.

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

FORMAT_VERSION = 1   # the newest compiled song format (song.bin) this player understands

# Note codes, one byte a cell: 0 = nothing new ("..."), 1-96 = the notes C-0 to B-7, 97 = stop ("===").
NOTHING = 0
STOP = 97
NO_VOLUME = 255      # a volume byte meaning "no change" ("...")


def frequency(code):
    # Note code -> Hz. Code 1 (C-0) is MIDI note 12; MIDI note 69 is A4, 440 Hz.
    return 440 * 2 ** ((code + 11 - 69) / 12)


# --- Reading the song ---
# The song is in song.bin: the song you write (song.py, text) packed into bytes by tools/compile_song.py,
# so a whole song fits beside the player. What each byte means is in docs/song_format.md ("The compiled
# song").

song = {"title": "", "by": "", "bpm": 125, "speed": 6, "restart": 0, "order": b"", "message": []}
instruments = {}  # number -> [name, sound, settings]
patterns = {}     # number -> [rows, notes, instruments, volumes, effects, amounts]: each a bytearray,
                  # 4 bytes (voices) a row

# Effects, one byte a cell: 0 = none ("..."), otherwise the effect's character, 0-F, plus 1. The amount is
# the two hex digits after it, as a number: "A04" -> effect "A" (11), amount 4; "EC3" -> effect "E" (15),
# amount 0xC3 (as in .xm files, the E effects keep which one in the first digit).

# Each cell in song.bin starts with a byte of flags saying which parts follow (an empty cell is just 0).
HAS_NOTE = 1
HAS_INSTRUMENT = 2
HAS_VOLUME = 4
HAS_EFFECT = 8


def read_text(data, i):
    # A piece of text in song.bin: a byte for how long it is, then its letters. Returns [the text, where the
    # next thing starts].
    n = data[i]
    return [str(data[i + 1:i + 1 + n], "utf-8"), i + 1 + n]


def read_song(filename):
    f = open(filename, "rb")
    data = f.read()
    f.close()
    if data[:6] != b"TBSONG":
        raise ValueError("not a compiled Techno:bit song: make song.bin with tools/compile_song.py")
    if data[6] > FORMAT_VERSION:
        raise ValueError("song.bin is too new for this player")
    song["bpm"] = data[7]
    song["speed"] = data[8]
    song["restart"] = data[9]
    count = data[10]
    song["order"] = data[11:11 + count]
    i = 11 + count
    song["title"], i = read_text(data, i)
    song["by"], i = read_text(data, i)
    count = data[i]
    i = i + 1
    for k in range(count):
        line, i = read_text(data, i)
        song["message"].append(line)
    # The instruments: each a number, then its text, as in the song: "lead square volume=64".
    count = data[i]
    i = i + 1
    for k in range(count):
        number = data[i]
        text, i = read_text(data, i + 1)
        parts = text.split()
        settings = {}
        for setting in parts[2:]:
            name, value = setting.split("=")
            settings[name] = int(value)
        instruments[number] = [parts[0], parts[1], settings]
    # The patterns: each a number, how many rows (less 1, so 256 fits in a byte), then every cell, row by row.
    count = data[i]
    i = i + 1
    for k in range(count):
        number = data[i]
        rows = data[i + 1] + 1
        i = i + 2
        cells = rows * VOICES
        notes = bytearray(cells)
        insts = bytearray(cells)
        volumes = bytearray(cells)
        effects = bytearray(cells)
        amounts = bytearray(cells)
        for c in range(cells):
            volumes[c] = NO_VOLUME
            flags = data[i]
            i = i + 1
            if flags & HAS_NOTE:
                notes[c] = data[i]
                i = i + 1
            if flags & HAS_INSTRUMENT:
                insts[c] = data[i]
                i = i + 1
            if flags & HAS_VOLUME:
                volumes[c] = data[i]
                i = i + 1
            if flags & HAS_EFFECT:
                effects[c] = data[i]
                amounts[c] = data[i + 1]
                i = i + 2
        patterns[number] = [rows, notes, insts, volumes, effects, amounts]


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
    # instrument (a ".." means the voice's last one) and note, and draw each sound that's needed, once.
    # An arpeggio (0xy) also needs the voice's note x and y semitones up.
    needed = []
    current = [0] * VOICES
    last = [0] * VOICES
    for p in song["order"]:
        pattern = patterns[p]
        for i in range(pattern[0] * VOICES):
            v = i % VOICES
            if pattern[2][i]:
                current[v] = pattern[2][i]
            code = pattern[1][i]
            if code == STOP:
                last[v] = 0
            elif code != NOTHING:
                last[v] = code
            if current[v] and last[v]:
                codes = []
                if code != NOTHING and code != STOP:
                    codes.append(code)
                if pattern[4][i] == 1:
                    for up in (pattern[5][i] >> 4, pattern[5][i] & 15):
                        if last[v] + up < STOP:
                            codes.append(last[v] + up)
                for c in codes:
                    key = current[v] * 128 + c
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
    # A row is "speed" TICKS, the small steps that effects happen on. A tick lasts 2.5 / bpm seconds
    # (as in .xm files). In quarter-samples (so it all stays whole numbers): 2.5 / bpm x 7812.5 x 4 =
    # 78125 / bpm. So each tick adds 78125 to what's owed, and a frame (32 samples = 128 quarter-samples)
    # pays back bpm x 128 of it. A tick is about 4 frames, so a tick's frames are 3, 4 or 5.
    TICK_OWES = 78125
    frame_pays = song["bpm"] * 128
    speed = song["speed"]
    order = song["order"]
    owed = 0
    flip = 0
    clock = 0                     # samples played since the song began: the song clock
    playing = [SILENCE] * VOICES  # what each voice is playing
    at = [0] * VOICES             # where each voice reads next
    instrument = [0] * VOICES     # each voice's last instrument
    volume = [64] * VOICES        # each voice's volume, 0-64
    scale = [1.0] * VOICES        # the same as a fraction, worked out each tick
    slide = [0] * VOICES          # each voice's last volume slide amount (for A00)
    note = [0] * VOICES           # each voice's note code (0: none), for arpeggios
    shifted = [False] * VOICES    # True while an arpeggio has moved a voice off its own note
    position = 0                  # where we are in the order list
    loops = 0
    extra = spare  # our own name for the spare frame: "extra *= ..." below would hide "spare" otherwise
    r = 0                         # the row to start the next pattern at
    while True:
        pattern = patterns[order[position]]
        if r >= pattern[0]:
            r = 0
        jump = -1                 # set by a B effect: the order list position to go to after this row
        break_row = -1            # set by a D effect: the row to start the next pattern at
        while r < pattern[0]:
            if button_b.was_pressed():
                return
            tick = 0
            while tick < speed:
                # The cells. Each one starts on tick 0, or later if it has a note delay (EDx).
                v = 0
                while v < VOICES:
                    i = r * VOICES + v
                    effect = pattern[4][i]
                    amount = pattern[5][i]
                    starts = 0
                    if effect == 15 and amount >> 4 == 13:
                        starts = amount & 15  # EDx: start x ticks late
                    if tick == starts:
                        if pattern[2][i]:
                            instrument[v] = pattern[2][i]
                        code = pattern[1][i]
                        if code == STOP:
                            playing[v] = SILENCE
                            at[v] = 0
                            note[v] = 0
                        elif code != NOTHING and instrument[v]:
                            note[v] = code
                            sound = sounds[instrument[v] * 128 + code]
                            playing[v] = sound
                            if sound[3]:
                                at[v] = clock % sound[1]  # a note: where it would be since the song began
                            else:
                                at[v] = 0  # a drum: from its start
                            volume[v] = 64  # a new note starts at its instrument's full volume...
                        if pattern[3][i] != NO_VOLUME:
                            volume[v] = pattern[3][i]  # ...unless the volume part says otherwise
                        if effect == 13:
                            volume[v] = min(amount, 64)  # Cxx: set the volume (hex, as in .xm: C40 = 64)
                    if tick == 0:
                        # The effects that act once, at the start of the row.
                        if effect == 12:
                            jump = amount  # Bxx: jump to position xx after this row
                        elif effect == 14:
                            break_row = (amount >> 4) * 10 + (amount & 15)  # Dxx: as in .xm, D10 = row 10
                        elif effect == 16 and amount > 0:
                            if amount < 32:
                                speed = amount  # Fxx under 20 hex: the speed (ticks a row)
                            else:
                                frame_pays = amount * 128  # Fxx from 20 hex: the bpm
                    if effect == 11:
                        # Axy: volume slide, x up or y down on every tick but the first (as in .xm).
                        # A00 slides by this voice's last amount.
                        if amount:
                            slide[v] = amount
                        if tick > 0:
                            if slide[v] >> 4:
                                volume[v] = min(volume[v] + (slide[v] >> 4), 64)
                            else:
                                volume[v] = max(volume[v] - (slide[v] & 15), 0)
                    if effect == 1 and note[v]:
                        # 0xy: arpeggio. Ticks 0, 1, 2, 0, 1, 2...: the note, x semitones up, y up.
                        up = 0
                        if tick % 3 == 1:
                            up = amount >> 4
                        elif tick % 3 == 2:
                            up = amount & 15
                        sound = sounds.get(instrument[v] * 128 + note[v] + up)
                        if sound and sound[3] and playing[v] is not sound:
                            playing[v] = sound
                            at[v] = clock % sound[1]
                        shifted[v] = True
                    elif tick == 0 and shifted[v]:
                        # The row after an arpeggio: back to the voice's own note.
                        sound = sounds.get(instrument[v] * 128 + note[v])
                        if note[v] and sound and sound[3] and playing[v] is not sound:
                            playing[v] = sound
                            at[v] = clock % sound[1]
                        shifted[v] = False
                    if effect == 15 and amount >> 4 == 12 and tick == amount & 15:
                        volume[v] = 0  # ECx: cut the note at tick x
                    scale[v] = volume[v] / 64
                    v = v + 1
                # The frames this tick owes.
                owed = owed + TICK_OWES
                n = owed // frame_pays
                owed = owed - n * frame_pays
                tick = tick + 1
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
            if jump >= 0 or break_row >= 0:
                break  # a B or D effect: this pattern ends after this row
            r = r + 1
        # The next pattern: from row 0, or the row a D effect asked for.
        r = 0
        if break_row >= 0:
            r = break_row
        if jump >= 0:
            if jump <= position:
                loops = loops + 1  # jumping back: the song has gone round
            position = jump
        else:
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
read_song("song.bin")
print("Song: " + song["title"] + ("  by " + song["by"] if song["by"] else ""))
for line in song["message"]:
    print("  " + line)
print("bpm " + str(song["bpm"]) + ", speed " + str(song["speed"]) + "; " + str(len(patterns))
      + " patterns, " + str(len(song["order"])) + " in the order list, " + str(len(instruments)) + " instruments")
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
