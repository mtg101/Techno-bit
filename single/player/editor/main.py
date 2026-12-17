# The player without its comments, made by tools/make_editor_copy.py: read ../main.py for the explanations.




























import gc
import time
import random
from microbit import display, button_a, button_b, Image
import audio
try:
	import oled
except ImportError:
	oled = None
try:
	import strip
except ImportError:
	strip = None

RATE = 7812.5
FRAME = 32
VOICES = 4
LONGEST = 400
GOOD_ENOUGH = 0.001
LOUDEST = 31
LOOPS = 0

FORMAT_VERSION = 2


NOTHING = 0
STOP = 97
NO_VOLUME = 255


def frequency(code):

	return 440 * 2 ** ((code + 11 - 69) / 12)







song = {"title": "", "by": "", "bpm": 125, "speed": 6, "restart": 0, "order": b"", "message": []}
instruments = {}



SQUARE = 0
TRIANGLE = 1
SAW = 2
NOISE = 3
DRAWN = 4
patterns = {}
song_data = b""



row_notes = bytearray(VOICES)
row_insts = bytearray(VOICES)
row_volumes = bytearray(VOICES)
row_effects = bytearray(VOICES)
row_amounts = bytearray(VOICES)






HAS_NOTE = 1
HAS_INSTRUMENT = 2
HAS_VOLUME = 4
HAS_EFFECT = 8


def read_text(data, i):


	n = data[i]
	return [str(data[i + 1:i + 1 + n], "utf-8"), i + 1 + n]


def read_row(at):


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








NOISE_LENGTH = 1024


def find_loop(freq):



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


	length, cycles = find_loop(freq)
	samples = bytearray(length + FRAME)
	for i in range(length + FRAME):
		q = (i * cycles) % length
		if wave == SQUARE:

			if q * 100 < length * shape:
				samples[i] = 128 + LOUDEST
			else:
				samples[i] = 128 - LOUDEST
			continue
		if wave == TRIANGLE:
			up = 4 * q / length
			if up < 2:
				value = up - 1
			else:
				value = 3 - up
		elif wave == SAW:
			value = 2 * q / length - 1
		else:

			value = (shape[q * len(shape) // length] - 7.5) / 7.5
		samples[i] = int(128.5 + LOUDEST * value)
	return [samples, length, memoryview(samples)]


def draw_noise(hold):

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

	if code >= 49:
		return 1
	return int(2 ** ((49 - code) / 12) + 0.5)


def draw_silence():
	samples = bytearray(FRAME * 2)
	for i in range(FRAME * 2):
		samples[i] = 128
	return [samples, FRAME, memoryview(samples)]


SILENCE = draw_silence()
sounds = {}


def sound_key(number, code, duty):
	return (number * 128 + code) * 128 + duty


def envelope_at(envelope, t):

	values = envelope[0]
	n = len(values)
	if t < n:
		return values[t]
	if envelope[1] < 0:
		return values[n - 1]
	return values[envelope[1] + (t - n) % (n - envelope[1])]


def draw_sounds():




	played = {}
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
	random.seed(1)
	noises = {}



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




outs = [audio.AudioFrame(), audio.AudioFrame()]
spare = audio.AudioFrame()
quiet = audio.AudioFrame()
quiet.copyfrom(SILENCE[2][0:FRAME])
PAUSED = Image("09090:09090:09090:09090:09090")
STOPPED = Image.SQUARE
again = False





now = [0, 0, 0, 0, None]
voice_note = [0] * VOICES
voice_level = [0.0] * VOICES
voice_sound = [SILENCE] * VOICES
voice_inst = [0] * VOICES



stats = [0, 0, 0, 0, 0, 0]
SLOW = 2500
LONG_WAIT = 6500


def play():

	global again




	TICK_OWES = 78125
	frame_pays = song["bpm"] * 128
	speed = song["speed"]
	order = song["order"]
	owed = 0
	flip = 0
	clock = 0
	playing = voice_sound
	at = [0] * VOICES
	instrument = [0] * VOICES
	volume = [64] * VOICES
	scale = voice_level
	slide = [0] * VOICES
	note = voice_note
	sounding = voice_inst
	age = [0] * VOICES
	position = 0
	loops = 0
	for v in range(VOICES):
		note[v] = 0
		scale[v] = 1.0
		playing[v] = SILENCE
		sounding[v] = 0
	extra = spare
	r = 0
	notes = row_notes
	insts = row_insts
	volumes = row_volumes
	effects = row_effects
	amounts = row_amounts
	while True:
		pattern = patterns[order[position]]
		if r >= pattern[0]:
			r = 0
		cells_at = pattern[1]
		k = 0
		while k < r:
			cells_at = read_row(cells_at)
			k = k + 1
		jump = -1
		break_row = -1
		while r < pattern[0]:

			if button_b.was_pressed():
				return
			if button_a.was_pressed():

				display.show(PAUSED)
				while not button_a.was_pressed():
					if button_b.was_pressed():
						again = True
						return
					yield quiet
				display.show(Image.MUSIC_QUAVER)
				stats[3] = time.ticks_us()
			cells_at = read_row(cells_at)
			now[0] = position
			now[1] = order[position]
			now[2] = r
			now[3] = now[3] + 1
			tick = 0
			while tick < speed:

				v = 0
				while v < VOICES:
					effect = effects[v]
					amount = amounts[v]
					starts = 0
					if effect == 15 and amount >> 4 == 13:
						starts = amount & 15
					if tick == starts:
						if insts[v]:
							instrument[v] = insts[v]
						code = notes[v]
						if code == STOP:
							playing[v] = SILENCE
							at[v] = 0
							note[v] = 0
						elif code != NOTHING and instrument[v]:
							note[v] = code
							sounding[v] = instrument[v]
							age[v] = 0
							volume[v] = 64
						if volumes[v] != NO_VOLUME:
							volume[v] = volumes[v]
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
					if effect == 15 and amount >> 4 == 12 and tick == amount & 15:
						volume[v] = 0
					if note[v]:
						wave, shape, vol_env, pitch_env, duty_env = instruments[sounding[v]]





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
								at[v] = clock % sound[1]


						loud = volume[v] * 64
						if vol_env:
							loud = volume[v] * envelope_at(vol_env, age[v])
						scale[v] = loud / 4096
						age[v] = age[v] + 1
					else:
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
							if scale[0] < 1:
								out *= scale[0]
						else:
							extra.copyfrom(sound[2][a:a + FRAME])
							if scale[v] < 1:
								extra *= scale[v]
							out += extra
						a = a + FRAME
						if a >= sound[1]:
							a = a - sound[1]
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
gc.collect()


first_play = play()
draw_sounds()
took = time.ticks_diff(time.ticks_ms(), start)
gc.collect()
print("Read and drew " + str(len(sounds)) + " sounds in (ms): " + str(took))
print("Memory used by the song and its sounds (bytes): " + str(free_before - gc.mem_free()))
print("Free memory (bytes): " + str(gc.mem_free()))




screen = None
if oled:
	screen = oled.start(song, patterns, song_data, now, voice_note, voice_level, voice_sound, outs)
	gc.collect()

lights = None
if strip:
	lights = strip.start(now, voice_note, voice_level, voice_inst, row_notes)
	gc.collect()


button_a.was_pressed()
button_b.was_pressed()
while True:

	again = False
	for i in range(len(stats)):
		stats[i] = 0
	display.show(Image.MUSIC_QUAVER)
	start = time.ticks_ms()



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
		continue

	display.show(STOPPED)
	while True:
		a = button_a.was_pressed()
		b = button_b.was_pressed()
		if a or b:
			break
		time.sleep_ms(50)
