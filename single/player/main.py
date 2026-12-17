# Techno:bit single: the player
#
# Plays a whole tune on one micro:bit V2: four voices mixed together through the built-in speaker.
# The tune is written in song.py, in the Techno:bit song format (docs/song_format.md): a text you can read,
# laid out like a tracker. tools/compile_song.py packs it into song.bin, small enough for the micro:bit.
# Put both files on the micro:bit: this one (main.py) and song.bin.
#
# The song starts as soon as the board does. As in .xm files, it plays to the end of its order list, goes
# back to its "restart" position, and plays on. The buttons:
#   A   pause, and A again to carry on from the same place
#   B   stop (while it plays); start again from the beginning (while it's paused or stopped)
# A also plays a stopped song from the beginning.
#
# How it makes sound (tests 1-6 in the folder above found all this out):
#   - The speaker plays 7,812.5 samples (numbers 0-255) a second, handed over 32 at a time in an
#     AudioFrame. 128 is silence.
#   - A NOTE is an EXACT LOOP: a short run of samples holding (almost exactly) a whole number of the
#     note's cycles. Each frame copies the next 32 samples from it, going round and round.
#   - INSTRUMENTS come from the song: a wave (square, triangle, saw, noise or one drawn by hand), and
#     envelopes that change its volume, pitch and duty a tick at a time. Every sound an instrument can
#     make is drawn before the song starts. A drum is an instrument whose volume envelope ends at 0.
#   - MIXING: each frame, voice 0 is copied in and voices 1-3 are added (+=).
#   - The SONG CLOCK: a note starts where it would be if it had been playing since the song began, so
#     two voices on the same note never cancel each other out.
#
# Plays notes, note-offs, instruments and their envelopes, the volume column, and these effects: 0xy arpeggio, Axy volume slide,
# Bxx jump, Cxx set volume, Dxx pattern break, Fxx speed or bpm, ECx note cut, EDx note delay. Other effects
# are read but not played yet.

import gc
import time
import random
from microbit import display, button_a, button_b, Image
import audio
try:
    import oled  # a screen, if oled.py is on the micro:bit too: loaded first, while the memory is in one piece
except ImportError:
    oled = None
try:
    import strip  # an LED strip, if strip.py is on the micro:bit too (loaded early, for the same reason)
except ImportError:
    strip = None

RATE = 7812.5        # samples a second: the micro:bit's speaker always plays at this rate
FRAME = 32           # samples in one AudioFrame (always 32)
VOICES = 4
LONGEST = 400        # the longest loop we look for, in samples
GOOD_ENOUGH = 0.001  # a loop whose pitch is this close (0.1%, under 2 cents: too little to hear) will do
LOUDEST = 31         # how far a voice at volume 64 swings above and below 128: four together = 124, no clip
LOOPS = 0            # 0: play until B stops it. A number: stop after going round the song that many times

FORMAT_VERSION = 2   # the newest compiled song format (song.bin) this player understands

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
instruments = {}  # number -> [wave, its duty or drawn points, volume, pitch, duty]: the last three are
                  # envelopes, each [numbers, where the loop starts (-1: no loop)], or None if the song has none

# Waves, as numbered in song.bin.
SQUARE = 0
TRIANGLE = 1
SAW = 2
NOISE = 3
DRAWN = 4
patterns = {}     # number -> [rows, where its cells start in song_data]
song_data = b""   # song.bin, kept as it is: the patterns stay packed (an unpacked row takes 20 bytes, a packed
                  # one about 6), and each row is unpacked just before it plays (read_row)

# One row's cells, unpacked by read_row: for each voice, its note, instrument, volume, effect and amount.
row_notes = bytearray(VOICES)
row_insts = bytearray(VOICES)
row_volumes = bytearray(VOICES)
row_effects = bytearray(VOICES)
row_amounts = bytearray(VOICES)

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


def read_row(at):
    # Unpack the row whose cells start at byte "at" of song_data into row_notes, row_insts, row_volumes,
    # row_effects and row_amounts. Returns where the next row starts.
    data = song_data
    for v in range(VOICES):
        flags = data[at]
        at = at + 1
        row_notes[v] = NOTHING
        row_insts[v] = 0
        row_volumes[v] = NO_VOLUME
        row_effects[v] = 0
        row_amounts[v] = 0
        if flags & HAS_NOTE:
            row_notes[v] = data[at]
            at = at + 1
        if flags & HAS_INSTRUMENT:
            row_insts[v] = data[at]
            at = at + 1
        if flags & HAS_VOLUME:
            row_volumes[v] = data[at]
            at = at + 1
        if flags & HAS_EFFECT:
            row_effects[v] = data[at]
            row_amounts[v] = data[at + 1]
            at = at + 2
    return at


def read_song(filename):
    global song_data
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
    # The instruments: each its number, its wave (and the square's duty, or a drawn wave's points), then its
    # volume, pitch and duty envelopes: each how many numbers (0: none), where its loop starts (255: none),
    # then the numbers (a pitch is packed as pitch + 64, so it's never below 0).
    count = data[i]
    i = i + 1
    for k in range(count):
        number = data[i]
        wave = data[i + 1]
        i = i + 2
        shape = 0
        if wave == SQUARE:
            shape = data[i]
            i = i + 1
        elif wave == DRAWN:
            shape = data[i + 1:i + 1 + data[i]]
            i = i + 1 + data[i]
        envelopes = []
        for e in range(3):
            n = data[i]
            if n == 0:
                envelopes.append(None)
                i = i + 1
                continue
            loop = data[i + 1]
            if loop == 255:
                loop = -1
            values = list(data[i + 2:i + 2 + n])
            if e == 1:
                for j in range(n):
                    values[j] = values[j] - 64
            envelopes.append([values, loop])
            i = i + 2 + n
        instruments[number] = [wave, shape] + envelopes
    # The patterns: each a number, how many rows (less 1, so 256 fits in a byte), then every cell, row by row.
    # They stay packed in song_data: here we only note where each one's cells start (and step over them).
    song_data = data
    count = data[i]
    i = i + 1
    for k in range(count):
        number = data[i]
        rows = data[i + 1] + 1
        i = i + 2
        patterns[number] = [rows, i]
        for r in range(rows):
            i = read_row(i)


# --- Drawing the sounds ---
# Every sound is drawn before the song starts, so playing only copies samples. A sound is a list: [its
# samples, its length, a memoryview of the samples]. Each is a loop, played round and round: a note's loop
# holds a whole number of its cycles; noise is a long run of random samples. A drum is a sound like any other,
# whose volume envelope ends at 0.

NOISE_LENGTH = 1024  # samples in a noise loop (about a seventh of a second)


def find_loop(freq):
    # The loop length (32-400 samples) that holds closest to a whole number of cycles: [length, cycles].
    # "off" is how far out of tune that loop would play the note: how far it is from a whole number of
    # cycles, shared out over the cycles it holds. The shortest loop that's GOOD_ENOUGH saves memory.
    period = RATE / freq
    best = [0, 0]
    best_off = 1.0
    for length in range(FRAME, LONGEST + 1):
        cycles = int(length / period + 0.5)
        if cycles < 1:
            continue
        off = abs(length / period - cycles) / cycles
        if off < best_off:
            best = [length, cycles]
            best_off = off
            if off < GOOD_ENOUGH:
                break
    return best


def draw_wave(wave, shape, freq):
    # A note: an exact loop of the wave, with 32 extra samples on the end so a frame never has to wrap round
    # in the middle. For each sample, q says where it is in its cycle, out of "length" (0 = the start).
    length, cycles = find_loop(freq)
    samples = bytearray(length + FRAME)
    for i in range(length + FRAME):
        q = (i * cycles) % length
        if wave == SQUARE:
            # High for "shape" % of each cycle (the duty), low for the rest.
            if q * 100 < length * shape:
                samples[i] = 128 + LOUDEST
            else:
                samples[i] = 128 - LOUDEST
            continue
        if wave == TRIANGLE:
            up = 4 * q / length        # 0 to 4 over a cycle: up from -1 to 1, then down again
            if up < 2:
                value = up - 1
            else:
                value = 3 - up
        elif wave == SAW:
            value = 2 * q / length - 1  # a ramp from -1 up to 1, then a drop
        else:
            # A drawn wave: its points (0-15) spread over one cycle, 7.5 in the middle.
            value = (shape[q * len(shape) // length] - 7.5) / 7.5
        samples[i] = int(128.5 + LOUDEST * value)
    return [samples, length, memoryview(samples)]


def draw_noise(hold):
    # Noise: random samples, each held for "hold" samples (1 = plain hiss; more = rougher and darker).
    samples = bytearray(NOISE_LENGTH + FRAME)
    level = 128
    for i in range(NOISE_LENGTH):
        if i % hold == 0:
            level = 128 + random.randint(-LOUDEST, LOUDEST)
        samples[i] = level
    for i in range(FRAME):
        samples[NOISE_LENGTH + i] = samples[i]
    return [samples, NOISE_LENGTH, memoryview(samples)]


def noise_hold(code):
    # Noise on C-4 (code 49) and above is plain hiss; each octave lower holds each sample twice as long.
    if code >= 49:
        return 1
    return int(2 ** ((49 - code) / 12) + 0.5)


def draw_silence():
    samples = bytearray(FRAME * 2)
    for i in range(FRAME * 2):
        samples[i] = 128
    return [samples, FRAME, memoryview(samples)]


SILENCE = draw_silence()
sounds = {}  # sound_key(instrument, note code, duty) -> its sound


def sound_key(number, code, duty):
    return (number * 128 + code) * 128 + duty


def envelope_at(envelope, t):
    # An envelope's number at tick t of a note: past the end, the last number holds, or the loop goes round.
    values = envelope[0]
    n = len(values)
    if t < n:
        return values[t]
    if envelope[1] < 0:
        return values[n - 1]
    return values[envelope[1] + (t - n) % (n - envelope[1])]


def draw_sounds():
    # Which instrument plays which note? Walk through the order list, keeping track of each voice's
    # instrument (a ".." means the voice's last one) and note. An arpeggio (0xy) also needs the note x and y
    # semitones up. Then each instrument also needs every step of its pitch envelope, and every duty of its
    # duty envelope: draw each sound that's needed, once.
    played = {}  # instrument x 128 + note code -> the arpeggio steps it's played with (0 = the note itself)
    current = [0] * VOICES
    last = [0] * VOICES
    for p in song["order"]:
        rows, at = patterns[p]
        for r in range(rows):
            at = read_row(at)
            for v in range(VOICES):
                if row_insts[v]:
                    current[v] = row_insts[v]
                code = row_notes[v]
                if code == STOP:
                    last[v] = 0
                elif code != NOTHING:
                    last[v] = code
                if current[v] and last[v]:
                    key = current[v] * 128 + last[v]
                    if key not in played:
                        played[key] = [0]
                    if row_effects[v] == 1:
                        for up in (row_amounts[v] >> 4, row_amounts[v] & 15):
                            if up not in played[key]:
                                played[key].append(up)
    random.seed(1)  # the noise comes out the same every time
    noises = {}     # hold -> its noise, shared by every noise instrument and note with that hold
    # Two rounds: the noises first, then the rest. A noise is the biggest piece of memory (1,056 bytes in one
    # piece). Drawn after the many small sounds, the free memory can be in gaps too small for it, even with
    # plenty free in all (Canon ran out like that, 13 Dec, with 22 KB free).
    for noise_round in (True, False):
        for key in sorted(played):
            number = key // 128
            wave, shape, volume, pitch, duty = instruments[number]
            if (wave == NOISE) != noise_round:
                continue
            steps = [0]
            if pitch:
                steps = pitch[0]
            duties = [0]
            if wave == SQUARE:
                duties = [shape]
                if duty:
                    duties = duty[0]
            for up in played[key]:
                for step in steps:
                    code = key % 128 + up + step
                    if code < 1 or code > 96:
                        continue
                    for d in duties:
                        k = sound_key(number, code, d)
                        if k in sounds:
                            continue
                        if wave == NOISE:
                            hold = noise_hold(code)
                            if hold not in noises:
                                noises[hold] = draw_noise(hold)
                            sounds[k] = noises[hold]
                        else:
                            sounds[k] = draw_wave(wave, d if wave == SQUARE else shape, frequency(code))


# --- Playing ---

outs = [audio.AudioFrame(), audio.AudioFrame()]  # two output frames, used in turn
spare = audio.AudioFrame()  # voices 1-3 are copied in here first: "+=" needs a frame, not a memoryview
quiet = audio.AudioFrame()  # a silent frame, played over and over while the song is paused
quiet.copyfrom(SILENCE[2][0:FRAME])
PAUSED = Image("09090:09090:09090:09090:09090")  # the pause sign: two bars
STOPPED = Image.SQUARE  # the stop sign: a square
again = False  # set by play() when B is pressed while paused: start the song again from the beginning

# What's playing, for anything that wants to show it (oled.py and strip.py, if they're there): the order list
# position, its pattern, the row, a count of rows started (it changes when a new row starts), and the frame just
# made for the speaker; and each voice's note code (0: none), how loud it is (0 to 1), the sound it's playing, and
# the instrument it started its note with.
now = [0, 0, 0, 0, None]
voice_note = [0] * VOICES
voice_level = [0.0] * VOICES
voice_sound = [SILENCE] * VOICES
voice_inst = [0] * VOICES

# Measured while playing: frames made, longest time making one, longest wait between the speaker's
# asks, when it last asked, frames that took over SLOW to make, waits over LONG_WAIT.
stats = [0, 0, 0, 0, 0, 0]
SLOW = 2500
LONG_WAIT = 6500


def play():
    # A generator: hands audio.play one mixed frame at a time.
    global again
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
    playing = voice_sound         # what each voice is playing (shared too)
    at = [0] * VOICES             # where each voice reads next
    instrument = [0] * VOICES     # each voice's last instrument
    volume = [64] * VOICES        # each voice's volume, 0-64
    scale = voice_level           # the same as a fraction, worked out each tick (shared: see "now" above)
    slide = [0] * VOICES          # each voice's last volume slide amount (for A00)
    note = voice_note             # each voice's note code (0: none; shared too)
    sounding = voice_inst         # the instrument each voice's note was started with (shared too)
    age = [0] * VOICES            # ticks since each voice's note started: where its envelopes are
    position = 0                  # where we are in the order list
    loops = 0
    for v in range(VOICES):
        note[v] = 0
        scale[v] = 1.0
        playing[v] = SILENCE
        sounding[v] = 0
    extra = spare  # our own name for the spare frame: "extra *= ..." below would hide "spare" otherwise
    r = 0                         # the row to start the next pattern at
    notes = row_notes             # this row's cells, unpacked by read_row (our own short names for them)
    insts = row_insts
    volumes = row_volumes
    effects = row_effects
    amounts = row_amounts
    while True:
        pattern = patterns[order[position]]
        if r >= pattern[0]:
            r = 0
        cells_at = pattern[1]     # where the pattern's packed cells start in song_data
        k = 0
        while k < r:
            cells_at = read_row(cells_at)  # a D effect can start a pattern partway: step over the rows before
            k = k + 1
        jump = -1                 # set by a B effect: the order list position to go to after this row
        break_row = -1            # set by a D effect: the row to start the next pattern at
        while r < pattern[0]:
            # The buttons, once a row: B stops the song; A pauses it.
            if button_b.was_pressed():
                return
            if button_a.was_pressed():
                # Paused: the song waits here, playing silence, until A (carry on from here) or B (start again).
                display.show(PAUSED)
                while not button_a.was_pressed():
                    if button_b.was_pressed():
                        again = True
                        return
                    yield quiet
                display.show(Image.MUSIC_QUAVER)
                stats[3] = time.ticks_us()  # the pause isn't a late frame: time the next wait from now
            cells_at = read_row(cells_at)  # unpack this row's cells
            now[0] = position
            now[1] = order[position]
            now[2] = r
            now[3] = now[3] + 1
            tick = 0
            while tick < speed:
                # The cells. Each one starts on tick 0, or later if it has a note delay (EDx).
                v = 0
                while v < VOICES:
                    effect = effects[v]
                    amount = amounts[v]
                    starts = 0
                    if effect == 15 and amount >> 4 == 13:
                        starts = amount & 15  # EDx: start x ticks late
                    if tick == starts:
                        if insts[v]:
                            instrument[v] = insts[v]
                        code = notes[v]
                        if code == STOP:
                            playing[v] = SILENCE
                            at[v] = 0
                            note[v] = 0
                        elif code != NOTHING and instrument[v]:
                            note[v] = code  # its sound is picked below, with the envelopes
                            sounding[v] = instrument[v]
                            age[v] = 0
                            volume[v] = 64  # a new note starts at full volume...
                        if volumes[v] != NO_VOLUME:
                            volume[v] = volumes[v]  # ...unless the volume part says otherwise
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
                    if effect == 15 and amount >> 4 == 12 and tick == amount & 15:
                        volume[v] = 0  # ECx: cut the note at tick x
                    if note[v]:
                        wave, shape, vol_env, pitch_env, duty_env = instruments[sounding[v]]
                        # This tick's sound: the note, plus the instrument's pitch envelope, plus an
                        # arpeggio (0xy: ticks 0, 1, 2, 0, 1, 2... add 0, x, y semitones), with the duty
                        # envelope's duty. Every one was drawn before the song started. Only worked out
                        # when it might have changed: a new note, a new row (an arpeggio may have ended),
                        # or an instrument whose pitch or duty moves, or an arpeggio.
                        if age[v] == 0 or tick == 0 or pitch_env or duty_env or effect == 1:
                            code = note[v]
                            if pitch_env:
                                code = code + envelope_at(pitch_env, age[v])
                            if effect == 1:
                                if tick % 3 == 1:
                                    code = code + (amount >> 4)
                                elif tick % 3 == 2:
                                    code = code + (amount & 15)
                            duty = 0
                            if wave == SQUARE:
                                duty = shape
                                if duty_env:
                                    duty = envelope_at(duty_env, age[v])
                            sound = sounds.get(sound_key(sounding[v], code, duty), SILENCE)
                            if playing[v] is not sound:
                                playing[v] = sound
                                at[v] = clock % sound[1]  # where it would be if it had played since the song began
                        # The volume: the voice's volume (the volume column, C and A effects) times the
                        # instrument's volume envelope, both out of 64.
                        loud = volume[v] * 64
                        if vol_env:
                            loud = volume[v] * envelope_at(vol_env, age[v])
                        scale[v] = loud / 4096
                        age[v] = age[v] + 1
                    else:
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
                            if scale[0] < 1:
                                out *= scale[0]
                        else:
                            extra.copyfrom(sound[2][a:a + FRAME])
                            if scale[v] < 1:
                                extra *= scale[v]
                            out += extra
                        a = a + FRAME
                        if a >= sound[1]:
                            a = a - sound[1]  # round its loop again
                        at[v] = a
                        v = v + 1
                    clock = clock + FRAME
                    n = n - 1
                    stats[0] = stats[0] + 1
                    made = time.ticks_diff(time.ticks_us(), t)
                    stats[1] = max(stats[1], made)
                    if made > SLOW:
                        stats[4] = stats[4] + 1
                    now[4] = out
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
gc.collect()  # clear away what reading left behind (the whole file was read in), so the sounds have room
# The first play of the song, made now: play() keeps all its names in one block of ~800 bytes, which may not
# be found once the sounds are drawn. (It starts when audio.play asks it for a frame.)
first_play = play()
draw_sounds()
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Read and drew " + str(len(sounds)) + " sounds in (ms): " + str(took))
print("Memory used by the song and its sounds (bytes): " + str(free_before - gc.mem_free()))
print("Free memory (bytes): " + str(gc.mem_free()))

# The screen, if oled.py is here: it shows the song as it plays (without it, the song just plays). It makes
# everything it needs now, before the song starts, in small pieces: there's plenty of memory, but after the
# sounds it's in pieces, and a big request might not be found.
screen = None
if oled:
    screen = oled.start(song, patterns, song_data, now, voice_note, voice_level, voice_sound, outs)
    gc.collect()
# The LED strip, if strip.py is here: the same, for a strip of lights on pin 1.
lights = None
if strip:
    lights = strip.start(now, voice_note, voice_level, voice_inst, row_notes)
    gc.collect()


button_a.was_pressed()  # forget any presses from before the song started
button_b.was_pressed()
while True:
    # Play the song from the beginning, until B stops it (or it ends, when LOOPS says).
    again = False
    for i in range(len(stats)):
        stats[i] = 0
    display.show(Image.MUSIC_QUAVER)
    start = time.ticks_ms()
    # The song plays by itself: the speaker asks play() for each frame when it needs one, and MicroPython
    # stops whatever this loop is doing to make it. So the sound always comes first; this loop only gets the
    # time in between, which is where a screen is drawn and the strip lit (oled.py and strip.py, if they're there).
    audio.play(first_play or play(), wait=False)
    first_play = None
    while audio.is_playing():
        if lights:
            lights.step()
        if screen:
            screen.step()
        else:
            time.sleep_ms(5 if lights else 20)
    took = time.ticks_diff(time.ticks_ms(), start)
    print("--- stopped ---")
    print("Frames played: " + str(stats[0]) + ", in (ms): " + str(took))
    print("Longest time making one frame (microseconds): " + str(stats[1]))
    print("Frames that took over " + str(SLOW) + " microseconds: " + str(stats[4]))
    print("Longest wait between frames (microseconds): " + str(stats[2]) + " (a frame lasts 4096)")
    print("Waits over " + str(LONG_WAIT) + " microseconds: " + str(stats[5]))
    if again:
        continue  # B while paused: straight back to the beginning
    # Stopped: the stop sign, until A or B plays it again from the beginning.
    display.show(STOPPED)
    while True:
        a = button_a.was_pressed()
        b = button_b.was_pressed()  # both asked every time, so neither press is left over for the song
        if a or b:
            break
        time.sleep_ms(50)
