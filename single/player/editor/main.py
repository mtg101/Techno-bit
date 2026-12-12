# The player without its comments, made by tools/make_editor_copy.py: read ../main.py for the explanations.




















import gc
import time
import random
from microbit import display, button_b, Image
import audio

RATE = 7812.5
FRAME = 32
VOICES = 4
LONGEST = 400
GOOD_ENOUGH = 0.003
LOUDEST = 31
LOOPS = 0

FORMAT_VERSION = 1


NOTHING = 0
STOP = 97
NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
NO_VOLUME = 255


def note_code(text):

    if text == "...":
        return NOTHING
    if text == "===":
        return STOP
    return NOTE_NAMES.index(text[:2]) + int(text[2]) * 12 + 1


def frequency(code):

    return 440 * 2 ** ((code + 11 - 69) / 12)




song = {"title": "", "by": "", "bpm": 125, "speed": 6, "restart": 0, "order": bytearray(0), "message": []}
instruments = {}
patterns = {}
effects_skipped = [0]


def read_song(filename):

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
            continue
        parts = line.split()
        word = parts[0]
        if first:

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






def find_loop(freq):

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


    length, cycles = find_loop(freq)
    samples = bytearray(length + FRAME)
    for i in range(length + FRAME):
        if (i * cycles) % length * 100 < length * duty:
            samples[i] = 128 + loud
        else:
            samples[i] = 128 - loud
    return [samples, length, memoryview(samples), True]


def one_shot(seconds):

    frames = int(seconds * RATE / FRAME) + 1
    samples = bytearray(frames * FRAME + FRAME)
    for i in range(len(samples)):
        samples[i] = 128
    return [samples, frames * FRAME, memoryview(samples), False]


def draw_kick(loud):

    drum = one_shot(0.12)
    samples = drum[0]
    count = int(0.12 * RATE)
    freq = 180.0
    drop = (45 / 180) ** (1 / count)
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
sounds = {}


def draw_sounds():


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
    random.seed(1)
    drums = {}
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




outs = [audio.AudioFrame(), audio.AudioFrame()]
spare = audio.AudioFrame()



stats = [0, 0, 0, 0, 0, 0]
SLOW = 2500
LONG_WAIT = 6500


def play():




    row_owes = song["speed"] * 78125
    frame_pays = song["bpm"] * 128
    order = song["order"]
    owed = 0
    flip = 0
    clock = 0
    playing = [SILENCE] * VOICES
    at = [0] * VOICES
    instrument = [0] * VOICES
    volume = [64] * VOICES
    scale = [1.0] * VOICES
    position = 0
    loops = 0
    extra = spare
    while True:
        pattern = patterns[order[position]]
        r = 0
        while r < pattern[0]:
            if button_b.was_pressed():
                return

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
                        at[v] = clock % sound[1]
                    else:
                        at[v] = 0
                    volume[v] = 64
                if pattern[3][i] != NO_VOLUME:
                    volume[v] = pattern[3][i]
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
                            a = a - sound[1]
                        else:
                            playing[v] = SILENCE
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

            position = song["restart"]
            loops = loops + 1
            if LOOPS and loops >= LOOPS:
                return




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

button_b.was_pressed()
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
