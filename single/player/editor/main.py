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
NO_VOLUME = 255


def frequency(code):

	return 440 * 2 ** ((code + 11 - 69) / 12)







song = {"title": "", "by": "", "bpm": 125, "speed": 6, "restart": 0, "order": b"", "message": []}
instruments = {}
patterns = {}







HAS_NOTE = 1
HAS_INSTRUMENT = 2
HAS_VOLUME = 4
HAS_EFFECT = 8


def read_text(data, i):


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





	TICK_OWES = 78125
	frame_pays = song["bpm"] * 128
	speed = song["speed"]
	order = song["order"]
	owed = 0
	flip = 0
	clock = 0
	playing = [SILENCE] * VOICES
	at = [0] * VOICES
	instrument = [0] * VOICES
	volume = [64] * VOICES
	scale = [1.0] * VOICES
	slide = [0] * VOICES
	note = [0] * VOICES
	shifted = [False] * VOICES
	position = 0
	loops = 0
	extra = spare
	r = 0
	while True:
		pattern = patterns[order[position]]
		if r >= pattern[0]:
			r = 0
		jump = -1
		break_row = -1
		while r < pattern[0]:
			if button_b.was_pressed():
				return
			tick = 0
			while tick < speed:

				v = 0
				while v < VOICES:
					i = r * VOICES + v
					effect = pattern[4][i]
					amount = pattern[5][i]
					starts = 0
					if effect == 15 and amount >> 4 == 13:
						starts = amount & 15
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
								at[v] = clock % sound[1]
							else:
								at[v] = 0
							volume[v] = 64
						if pattern[3][i] != NO_VOLUME:
							volume[v] = pattern[3][i]
						if effect == 13:
							volume[v] = min(amount, 64)
					if tick == 0:

						if effect == 12:
							jump = amount
						elif effect == 14:
							break_row = (amount >> 4) * 10 + (amount & 15)
						elif effect == 16 and amount > 0:
							if amount < 32:
								speed = amount
							else:
								frame_pays = amount * 128
					if effect == 11:


						if amount:
							slide[v] = amount
						if tick > 0:
							if slide[v] >> 4:
								volume[v] = min(volume[v] + (slide[v] >> 4), 64)
							else:
								volume[v] = max(volume[v] - (slide[v] & 15), 0)
					if effect == 1 and note[v]:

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

						sound = sounds.get(instrument[v] * 128 + note[v])
						if note[v] and sound and sound[3] and playing[v] is not sound:
							playing[v] = sound
							at[v] = clock % sound[1]
						shifted[v] = False
					if effect == 15 and amount >> 4 == 12 and tick == amount & 15:
						volume[v] = 0
					scale[v] = volume[v] / 64
					v = v + 1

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
			if jump >= 0 or break_row >= 0:
				break
			r = r + 1

		r = 0
		if break_row >= 0:
			r = break_row
		if jump >= 0:
			if jump <= position:
				loops = loops + 1
			position = jump
		else:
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
