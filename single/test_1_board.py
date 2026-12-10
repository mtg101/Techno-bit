# Techno:bit single, phase 1, test 1: what can this micro:bit do?
#
# No sound yet. This program asks the board some questions and prints the answers to the serial
# console (in python.microbit.org: "Send to micro:bit", then "Show serial"). At the end it scrolls a
# short summary across the LEDs too.
#
# What we want to know, before we try mixing sounds:
#   1. Which MicroPython is on the board.
#   2. How much memory (RAM) our program can use.
#   3. What an AudioFrame (a list of sound samples) can do: can we choose its length?
#      can we add two together (+) or make one quieter (*)? And how fast is mixing 4 voices that way?
#   4. How fast plain Python is at mixing 4 voices by hand, in case + and * aren't there.
#
# What we expect, from reading MicroPython's source (10 Dec 2026): a frame is always 32 samples, each
# 0-255 with 128 as silence. "a + b" adds b's distance from 128 to a and caps the result at 0 and 255
# (200 + 100 -> 200 + (100 - 128) = 172). "a * 0.5" halves the distance from 128 (200 -> 164).
# No long frames and no get_rate() in v2.1.2, the newest release. The board will tell us if that's right.
#
# Anything that might not exist is tried inside "try:", so a missing feature prints "no" instead of
# stopping the program.

import os
import gc
import time
from microbit import display
import audio

# One step (a 16th note at 150 BPM) lasts 100 ms. The speaker plays 7812.5 samples a second,
# so one step is about 781 samples.
STEP_SAMPLES = 781

results = []  # short answers for the LED summary


def report(question, answer):
    print(question + ": " + str(answer))


print("")
print("=== Techno:bit single: test 1 ===")

# --- 1. Which MicroPython? ---
u = os.uname()
report("MicroPython release", u.release)
report("MicroPython version", u.version)
results.append(u.release)

# --- 2. How much memory? ---
gc.collect()  # tidy up first, so the numbers are fair
report("Free memory (bytes)", gc.mem_free())
report("Used memory (bytes)", gc.mem_alloc())
report("One step's samples would fit this many times", gc.mem_free() // STEP_SAMPLES)

# --- 3. What can an AudioFrame do? ---
plain = audio.AudioFrame()
report("A plain AudioFrame holds this many samples", len(plain))

# 3a. Can we make a longer frame? (Newer MicroPython: AudioFrame(duration=..., rate=...),
#     duration in milliseconds.)
long_frame = None
try:
    long_frame = audio.AudioFrame(duration=100)
    report("AudioFrame(duration=100) holds", len(long_frame))
    results.append("long:yes")
except Exception as e:
    report("AudioFrame(duration=100)", "no (" + str(e) + ")")
    results.append("long:no")

# 3b. Can we ask a frame its sample rate?
try:
    report("Frame sample rate", plain.get_rate())
except Exception as e:
    report("frame.get_rate()", "no (" + str(e) + ")")

# 3c. Can we add, subtract and scale frames? Fill two frames with known numbers and look at the result.
a = audio.AudioFrame()
b = audio.AudioFrame()
for i in range(len(a)):
    a[i] = 200
    b[i] = 100
report("Frame a holds", a[0])
report("Frame b holds", b[0])

try:
    c = a + b
    report("a + b works, first sample is", c[0])
    results.append("+:yes")
except Exception as e:
    report("a + b", "no (" + str(e) + ")")
    results.append("+:no")

try:
    c = a - b
    report("a - b works, first sample is", c[0])
except Exception as e:
    report("a - b", "no (" + str(e) + ")")

try:
    c = a * 0.5
    report("a * 0.5 works, first sample is", c[0])
    results.append("*:yes")
except Exception as e:
    report("a * 0.5", "no (" + str(e) + ")")
    results.append("*:no")

# 3d. Mixing the frame way: one step is about 25 frames of 32 samples. For each frame, copy voice 1
#     into the output, then add voices 2, 3 and 4 into it. "+=" adds in place, so no new frames are
#     made and the memory doesn't fill up with old ones.
FRAMES_PER_STEP = STEP_SAMPLES // 32 + 1
f1 = audio.AudioFrame()
f2 = audio.AudioFrame()
f3 = audio.AudioFrame()
f4 = audio.AudioFrame()
out = audio.AudioFrame()
try:
    start = time.ticks_us()
    for n in range(FRAMES_PER_STEP):
        out.copyfrom(f1)
        out += f2
        out += f3
        out += f4
    took = time.ticks_diff(time.ticks_us(), start)
    report("Mixing 4 voices the frame way for one step took (microseconds)", took)
    report("...so one frame (needed every 4096 microseconds) took", took // FRAMES_PER_STEP)
    results.append("frames:" + str(took // 1000) + "ms")
except Exception as e:
    report("Mixing the frame way", "no (" + str(e) + ")")
    results.append("frames:no")

# --- 4. How fast is mixing by hand, in plain Python? ---
# Four voices, each one step long, added together sample by sample and divided by 4
# (">> 2" shifts the bits right twice, a quick way to divide by 4).
v1 = bytearray(STEP_SAMPLES)
v2 = bytearray(STEP_SAMPLES)
v3 = bytearray(STEP_SAMPLES)
v4 = bytearray(STEP_SAMPLES)
mix = bytearray(STEP_SAMPLES)
start = time.ticks_us()
for i in range(STEP_SAMPLES):
    mix[i] = (v1[i] + v2[i] + v3[i] + v4[i]) >> 2
took = time.ticks_diff(time.ticks_us(), start)
report("Mixing 4 voices by hand for one step took (microseconds)", took)
report("A step lasts (microseconds)", 100000)
results.append("mix:" + str(took // 1000) + "ms")

gc.collect()
report("Free memory at the end (bytes)", gc.mem_free())
print("=== done ===")

# The summary on the LEDs, e.g. "2.1.2 long:no +:no *:no mix:60ms"
summary = ""
for r in results:
    summary = summary + r + " "
display.scroll(summary)
