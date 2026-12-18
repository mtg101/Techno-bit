# Techno:bit single: an LED strip for the player (optional)
#
# Put this file on the micro:bit beside main.py and song.bin, with a strip of NeoPixel LEDs (WS2812 or SK6812,
# up to 30 of them are used) on croc clips: its data wire on pin 1, its GND on GND, and its power on 3V. Without
# this file, or without a strip, the song plays just the same.
#
# Strips are made for 5 volts, but our WS2812B and SK6812 strips show every colour on the micro:bit's 3V when
# they're kept dim (BRIGHT, below): all 30 lights of one, lit white. If a strip shows only red, check the clips:
# a poor contact loses some of the voltage, and red needs the least.
#
# The EFFECT, one of:
#   meter     the strip fills with how loud the song is: green, then yellow, then red at the top, with a peak
#             light that falls back slowly
#   rainbow   each new note lights the first LED in its note's colour (C red, round the rainbow to B), and the
#             colours slide along the strip: the tune leaves a trail
#   tracks    the strip in 4 parts, one for each track, lit while it plays a note, in its instrument's colour,
#             as bright as it's playing
# Only the effect picked goes on the board, to save space: lines between "# [meter]" and "# [end]" are only for
# the meter, and so on. tools/make_editor_copy.py cuts out the rest, sets the EFFECT line, and shortens what's
# left, for the tracker page to put on a board.
#
# Like the screen (oled.py), the strip only gets the time the sound leaves: main.py's loop calls step() between
# sound frames. Sending colours stops everything (about 0.9 ms for 10 LEDs, more for more; a sound frame lasts
# 4 ms), so it's only sent when something has changed, at most every EVERY ms.

from microbit import pin1
import neopixel
import time

EFFECT = "meter"     # what the strip shows: meter, rainbow or tracks (see above)

LEDS = 30            # how many LEDs the strip has, up to 30 (a longer strip: the rest stay dark). The tracker sets it
BLANK = 60           # lights made dark at the start: any strip up to this long starts clean (see Strip below)
EVERY = 30           # ms between looks at the song (the meter and the track lights)
BRIGHT = 32          # the brightest any colour gets (0-255): dim. On the micro:bit's 3V, a brighter strip draws
                     # more than the pin can give, the voltage drops, and blue (which needs the most) goes out
DARK = (0, 0, 0)
# [meter]
FALL_EVERY = 4       # the peak light falls back one LED every this many looks
# [end]
# [rainbow]
STOP = 97            # the note code for "===" (stop): not a note to show
# [end]


def colour(red, green, blue):
    # A colour from 0-255 parts, made dim: at most BRIGHT.
    return (red * BRIGHT // 255, green * BRIGHT // 255, blue * BRIGHT // 255)


# The colours, all made once here: a colour is a tuple, and making one while the song plays would leave
# garbage (see oled.py). Changing an LED is then just pointing it at a colour already made.
# [meter]
# Each LED, lit: green for the bottom 6 tenths of the strip, yellow up to 8 tenths, red at the top (10 LEDs: 6, 2
# and 2; 8 LEDs: 4, 2 and 2; 30 LEDs: 18, 6 and 6).
GREEN = colour(0, 255, 0)
YELLOW = colour(255, 180, 0)
RED = colour(255, 0, 0)
METER = [GREEN if i < LEDS * 6 // 10 else YELLOW if i < LEDS * 8 // 10 else RED for i in range(LEDS)]
# [end]
# [rainbow]
# The 12 notes of an octave round the colour wheel: C red, D yellow, E green, F# cyan, G# blue, A# purple.
NOTE_COLOURS = [colour(255, 0, 0), colour(255, 64, 0), colour(255, 160, 0), colour(200, 220, 0),
                colour(64, 255, 0), colour(0, 255, 64), colour(0, 255, 200), colour(0, 160, 255),
                colour(0, 40, 255), colour(100, 0, 255), colour(200, 0, 255), colour(255, 0, 140)]
# [end]
# [tracks]
# Each instrument's colour, from its number: 1 red, 2 blue, 3 green, 4 yellow, 5 purple, 6 cyan, 7 orange,
# 8 pink, then round again (9 red...). Each in 4 brightnesses: SHADES[k][n] is colour n at k quarters.
INSTRUMENT_COLOURS = [(255, 0, 0), (0, 60, 255), (0, 255, 0), (255, 200, 0), (160, 0, 255), (0, 255, 255),
                      (255, 90, 0), (255, 40, 160)]
SHADES = [[DARK] * 8] + [[colour(r * k // 4, g * k // 4, b * k // 4) for (r, g, b) in INSTRUMENT_COLOURS]
                         for k in range(1, 5)]
# Which track each LED shows: the strip in 4 parts, LED i for track i * 4 // LEDS (whole-number division: rounded
# down). 8 LEDs: 2 each (0 0 1 1 2 2 3 3); 30 LEDs: 8, 7, 8 and 7, as 4 doesn't go into 30 exactly.
PART = [i * 4 // LEDS for i in range(LEDS)]
# [end]


def start(now, voice_note, voice_level, voice_inst, row_notes):
    # Called by main.py before the song starts. Returns the strip (there's no way to ask if one is there: if
    # not, the colours just go nowhere).
    return Strip(now, voice_note, voice_level, voice_inst, row_notes)


class Strip:
    def __init__(self, now, voice_note, voice_level, voice_inst, row_notes):
        self.now = now
        self.voice_note = voice_note
        self.voice_level = voice_level
        self.voice_inst = voice_inst
        self.row_notes = row_notes
        # First, all the lights of a long strip made dark: lights past LEDS are never sent a colour, so without
        # this they'd keep whatever the program before left on them. (Sending 60 takes about 2 ms, before the
        # song starts.) Then the strip we use: just LEDS lights.
        blank = neopixel.NeoPixel(pin1, BLANK)
        blank.clear()
        blank.show()
        del blank
        self.lights = neopixel.NeoPixel(pin1, LEDS)
        self.shown = [DARK] * LEDS     # the colour of each LED, as last sent
        self.wanted = [DARK] * LEDS    # the colour each LED should be now
        self.looked_at = 0             # when (ms) the song was last looked at
        # [meter]
        self.height = 0                # LEDs lit, and the peak light (0: none)
        self.peak = 0
        self.falls = 0                 # looks since the peak last fell
        # [end]
        # [rainbow]
        self.row_seen = -1             # now[3] when the rows were last looked at
        # [end]
        # [tracks]
        self.lit = [DARK] * 4          # each track's colour this time
        # [end]
        self.send()                    # all dark to start with

    def send(self):
        # Send the wanted colours, if any LED has changed.
        same = True
        for i in range(LEDS):
            if self.wanted[i] is not self.shown[i]:
                self.lights[i] = self.wanted[i]
                self.shown[i] = self.wanted[i]
                same = False
        if not same:
            self.lights.show()

    # [meter]
    def meter(self):
        # How loud the 4 tracks are together (each 0 to 1, so 0 to 4; a song is usually under 2.5): the whole
        # strip for 2.5. It jumps up at once and falls back one LED a look; the peak light falls back more slowly.
        total = 0
        for v in range(4):
            if self.voice_note[v]:
                total = total + self.voice_level[v]
        h = min(LEDS, int(total * LEDS / 2.5))
        self.height = max(h, self.height - 1)
        self.falls = self.falls + 1
        if self.height >= self.peak:
            self.peak = self.height
            self.falls = 0
        elif self.falls >= FALL_EVERY:
            self.peak = self.peak - 1
            self.falls = 0
        for i in range(LEDS):
            lit = i < self.height or (i == self.peak - 1 and self.peak > 0)
            self.wanted[i] = METER[i] if lit else DARK
    # [end]

    # [rainbow]
    def rainbow(self):
        # A new row: if a track starts a note on it (the first track that does), every colour moves one LED
        # along and the first LED takes the note's colour.
        for v in range(4):
            code = self.row_notes[v]
            if code and code != STOP:
                wanted = self.wanted
                for i in range(LEDS - 1, 0, -1):
                    wanted[i] = wanted[i - 1]
                wanted[0] = NOTE_COLOURS[(code - 1) % 12]
                return
    # [end]

    # [tracks]
    def tracks(self):
        # Each track's colour: its instrument's, 1 to 4 quarters bright with how loud it is (any sound at all: at
        # least a quarter); dark when it has no note. Then each LED takes the colour of its track (PART).
        lit = self.lit
        for v in range(4):
            k = 0
            if self.voice_note[v] and self.voice_inst[v]:
                level = self.voice_level[v]
                k = min(4, int(level * 4))
                if k == 0 and level > 0:
                    k = 1
            lit[v] = SHADES[k][(self.voice_inst[v] - 1) % 8]
        for i in range(LEDS):
            self.wanted[i] = lit[PART[i]]
    # [end]

    def step(self):
        # main.py calls this over and over while the song plays: a look at the song, and the colours sent if
        # they've changed.
        # (Each effect checks EFFECT: the whole strip.py has all three. The board's copy has only the one picked.)
        # [rainbow]
        if EFFECT == "rainbow" and self.now[3] != self.row_seen:
            self.row_seen = self.now[3]
            self.rainbow()
            self.send()
        # [end]
        # [meter tracks]
        ms = time.ticks_ms()
        if EFFECT != "rainbow" and time.ticks_diff(ms, self.looked_at) >= EVERY:
            self.looked_at = ms
            # [meter]
            if EFFECT == "meter":
                self.meter()
            # [end]
            # [tracks]
            if EFFECT == "tracks":
                self.tracks()
            # [end]
            self.send()
        # [end]
