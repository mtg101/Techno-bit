# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 13 December 2026.

---

## The focus now: one micro:bit plays a whole tune

**The idea:** one micro:bit V2 plays a full 4-voice tune on its own. A **MicroPython** program (the player) mixes
the voices and plays them through the built-in speaker. Every sound is made by maths (square waves, noise, and
later triangle, saw and drawn waves), not recordings. Students write songs in the tracker web page (HTML,
JavaScript, Web Audio) on GitHub Pages. MicroPython, not MakeCode, so the band's Blocks rules don't apply here.
Kuro (10 Dec): "We're going to park the band version for now. The new focus is this single microbit version."

### Next (in this order, unless Kuro picks another)

1. [ ] **Polish the page:** mute/solo, copy/paste, transpose; a drawn-wave editor.
2. [ ] **Help** (Kuro, 11 Dec), for students who've never seen a tracker:
   - trackers explained: rows, channels, patterns, the order list, how time runs down the page;
   - hover help on every button and field;
   - the notes and the effects explained (what `C-4` means, what each effect code does), ideally with a
     little "hear it" button;
   - a library of example tunes to open, play and take apart. **Copyright, as for the band:** only
     out-of-copyright melodies (composer dead 70+ years, or traditional), arranged by us, and/or new tunes
     made with AI. Credit sources.
3. [ ] **Import `.mod` and `.xm` files** (Kuro, 11 Dec): open a ProTracker `.mod` or FastTracker `.xm`.
   - The notes and patterns mostly carry over; effects only where ours match (the rest dropped, with a list
     of what was dropped).
   - Their instruments are recorded samples, and the board has none. So the page plays each sample, and the
     student picks one of our waveform instruments (or a preset) to stand in for it.
   - Channels: mods often have more than 4; the student picks which 4 to keep (or the page suggests the
     busiest).
   - `band/tools/xm.py` already reads `.xm` files in Python: a guide for the JavaScript version.
   - Copyright: importing someone's mod to play with is fine for practice, but the example library (2) and
     anything shared stays out-of-copyright or our own.

### After that

- **Parked (12 Dec, Kuro: "park pitch slides, sort out instruments and test song"):** pitch slides (`1` up, `2`
  down, `3` slide to a note), the last effects. A sliding note's pitch changes every tick, so it needs a new loop
  drawn as it moves, which may be too slow for the board: a test of its own first.

### Possible extras: visual effects on an OLED or LED strips

Kuro (10 Dec): "possible extras for the single version: if it's hooked up to OLED or LED strips, we can use
those for fx". The breadboard project (`C:\Code\microbit\first_microbit_breadboard`) already has both working in
MicroPython (`micropython/strips.py`, `micropython/oled.py`), so there's code to start from.

**Ideas:**
- **LED strips:** a flash on each kick or snare, a colour per voice, a level meter from the mix, notes falling
  like a tracker (the band's NeoPixel ideas under "Parked" below fit here too).
- **OLED screen:** the tracker rows scrolling past, the song's name and pattern number, a little oscilloscope
  of the sound wave, the message from the song file.

**Things to find out first (only once the sound works: the sound comes first):**
- [ ] **Does it upset the sound?** The player has to hand the speaker a new 32-sample frame every 4 ms. Sending
      colours to a strip pauses everything for a moment (about 0.03 ms per LED, so 0.25 ms for 8). A whole OLED
      screen over I2C takes much longer (1 KB of pixels: tens of milliseconds), so it would have to be sent a bit
      at a time between frames, or only the part that changed. To measure on a board.
- [ ] **Memory:** the OLED needs a 1 KB copy of its screen, out of the same memory the sound cache uses.
- [ ] **Pins:** the OLED has to go on pins 19 and 20 (MicroPython v2.1.2 ignores other I2C pins: the
      breadboard's gotcha). Strips on pins 1 and 8, as on the breadboard; not pin 0, which carries the sound.
- [ ] **No OLED or strip plugged in:** the board must play exactly the same without them.

## Parked: the band version (8 boards, MakeCode)

Parked 10 Dec ("We're going to park the band version for now"). The six tunes, programs and hexes stay as they
are and keep working. These were next for it:

### An app or script to make tunes

The pieces already exist in `band/tools/` (check, convert, pretend micro:bit, read/write `.xm`); this step is about
putting them together so making a tune is quick, and maybe so students can do it themselves. (The single-board
tracker page may end up covering some of this.)

Decide first, before building anything:
- [ ] **Who is it for?** Us (Kuro and Claude) making tunes faster, or students making their own, or both?
- [ ] **What does it do?** Ideas, smallest first:
  - one command that runs all three tools in a row (check -> program -> pretend micro:bit) and says what to fix;
  - a web page: a student drops in an `.xm` and gets the checks and the program to paste into MakeCode, with
    nothing to install (it would redo the tools' work in JavaScript);
  - help writing the tune itself (e.g. building the drum and bass tracks around a melody).
- [ ] **Then a plan for the chosen one**, in small steps, before any code.

### NeoPixel strips: a light show for each board

Kuro (Dec): "using WS2812 / WS2812B ("NeoPixel") strips. eg each microbit gets a strip of 8 leds, and it acts
like a tracker showing notes falling down, with different colours for different instruments. Or each strip could
visualise in different ways."

**Ideas for what a strip shows** (8 LEDs = 8 rows = one bar):
- **Falling notes, like a tracker:** each row, everything moves down one LED and the new cell lights the top one,
  so the strip shows the last bar. Colour by sound: a colour per drum, and tones coloured by note (the 12 notes
  round the colour wheel) or all one colour per track.
- **Notes falling *towards* now:** the board already has its whole pattern in an array, so the strip can show the
  next 8 rows coming down to the bottom LED, which is "now" (like a rhythm game). Within a pattern that's easy;
  across a pattern's end the board can't be sure what's next until the radio number arrives (it could guess from
  the order list `song`, which every board has).
- **Other ways:** the whole strip flashes on a kick and fades; a level bar whose height is the note's pitch; a
  "comet" that runs along the strip each beat. Each track could pick a different style (every board runs the same
  program, so the style can be chosen by track number), or the style could follow the tune's sections.

**Things to find out before choosing:**
- [ ] **The hardware:** which strips (length, WS2812 or WS2812B), and how they connect: an edge-connector
      breakout board or crocodile clips. Power: each LED can draw up to about 60 mA at full white, far more than a
      micro:bit should give 8 of them, so keep the brightness low (MakeCode's NeoPixel blocks have a brightness
      setting); test it on a board.
- [ ] **The pin:** on the micro:bit V2, MakeCode also sends the sound out of pin P0 by default, so the strip
      probably needs P1 or P2. To check on a board.
- [ ] **Blocks:** MakeCode has a NeoPixel extension with real blocks, so it fits the Blocks rule. Check how many
      blocks it adds.
- [ ] **Timing:** sending 8 LEDs' colours takes about a quarter of a millisecond, tiny next to a 200 ms row, so it
      shouldn't upset the beat. Check with the clock-based row timing on a real board.
- [ ] **No strip plugged in:** a board without a strip must play exactly as now.
- [ ] **Then a plan**, in small steps. It changes the tracker code, so it goes into all six programs at once (the
      tracker code stays the same in every program), and the docs (README, tracker format: a "lights" section).
      A first step could be one board, one strip, one style, as a separate test project in MakeCode.

### Other band ideas

- Send each radio pattern number twice, in case one is missed.
- The first pattern can start up to ~20 ms late on some boards: fix only if it can be heard.
- Compile on the PC with MakeCode's command-line compiler (`pxt`).
- Keep the G&S Archive's `pp13.mid` in the project as a reference copy (Kuro to download it).
