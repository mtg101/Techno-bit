# Techno:bit: the plan

What's next, in order. When a step is done, tick it here and note it in `NOTES.md`, which is the history of what
we decided and why; this file only looks forward.

Last updated: 12 December 2026.

---

## The focus now: one micro:bit plays a whole tune

**The idea:** one micro:bit V2 plays a full 4-voice tune on its own. A **MicroPython** program (the player) mixes
the voices and plays them through the built-in speaker. Every sound is made by maths (square waves, noise, and
later triangle, saw and drawn waves), not recordings. Later, students write songs in a tracker web page (HTML,
JavaScript, Web Audio) on GitHub Pages. MicroPython, not MakeCode, so the band's Blocks rules don't apply here.
Kuro (10 Dec): "We're going to park the band version for now. The new focus is this single microbit version."

### Next (in this order, unless Kuro picks another)

1. [ ] **Effects in the player.** One small test song per effect, checked on the PC, then on a board.
   - [x] The player counts **ticks** (`speed` a row), as `.xm` does; with no effects it plays exactly as before
         (12 Dec).
   - [x] The effects that act at one moment (12 Dec): `B` jump, `C` set volume, `D` pattern break, `F` speed/bpm,
         `EC` note cut, `ED` note delay. On a board: no slower than before. Waiting for Kuro's ears.
   - [x] Effects that change a note while it plays (12 Dec): volume slide (`A`) and arpeggio (`0`; the chord's
         other notes are drawn before the song starts). On a board: works. Kuro: "yeah sound good".
   - [ ] Pitch slides (`1`, `2`, `3`): a sliding note needs a new loop drawn as it moves, which may be too slow.
         A test of their own first.
   - [x] **The player didn't fit any more** (12 Dec: 101% of the board's 20 KB with the example song). Fixed
         with tabs: the board copies are indented with a tab a level instead of 4 spaces (Kuro: "tabs yes"),
         both `single/tools/make_editor_copy.py` and our flasher. Now 83%.
   - [x] **Songs compiled for the board** (12 Dec; Kuro: "damn so little memory. Maybe we 'compile' our text
         file song into something more compact?", then "yep" to packed bytes): `single/tools/compile_song.py`
         checks `song.py` and packs it into `song.bin` as `.xm` packs patterns (~0.5 KB a 64-row pattern instead
         of 4.4); the player reads `song.bin`. Player + example song: 58% of the board's 20 KB.
2. [ ] **Instruments defined by the song, like a tracker file** (Kuro, 12 Dec: "we want the song to be able to
   define its own instruments, just like tracker files"). In format v1 a song's instrument only picks a sound the
   player already knows (`square`, `kick`, `snare`, `hat`), and the drums are drawn by code in the player.
   Instead, the song describes each sound itself, the way an `.xm` carries its own samples:
   - **a wave:** square (with duty), triangle, saw, noise, or a drawn wave (a list of about 32 numbers);
   - **envelopes:** lists of points for volume, pitch, arpeggio and duty, one point per tick (as in `.xm`, where
     `speed` is ticks per row). So a kick becomes "a square wave whose pitch falls fast and whose volume fades",
     written in the song, not in the player;
   - **the player has no sounds built in:** it only knows how to draw waves and follow envelopes;
   - **presets** (Kuro, 11 Dec) become ready-made instrument definitions that the tracker page drops into a song:
     drum kits (kick, snare, hats, crash...), and melody instruments named after real ones (trumpet, piano,
     guitar...) "even if they're not very like it". Many more than these examples.
   This changes the format (version 2): first settle with Kuro how an instrument is written in
   `single/docs/song_format.md`, then the player.
3. [ ] **A real song.** A whole tune (out of copyright), several patterns long: compiled, about 0.5 KB a
   pattern, and about 8 KB of the board's files are free beside the player, so ~16 different patterns. Checks the
   size, the memory (each pattern takes ~1.5 KB of RAM once read) and how the player copes with a busy song.
4. [ ] **The tracker web page** (GitHub Pages): a grid of 4 channels, 1-256 rows a pattern (as in the format),
   tracker keyboard, order list, `bpm` and `speed`; a preview that sounds like the board (a JavaScript copy of
   the player: same sample rate, bit depth and mixing); save the song as `song.py` and compiled as `song.bin` (a JavaScript copy of `compile_song.py`), and download
   the player; a
   meter that warns when a song won't fit. It comes after 1-3 because its preview copies whatever the player does.

**To watch:** the memory clear-outs (one every ~1.3 s) make one frame up to 8.8 ms late. The speaker's frames in
hand cover that now, but a busier song (effects, envelopes) could tip it over. The fix if so: small clear-outs of
our own at safe moments. With effects (12 Dec): the longest wait between the speaker's asks reached 9.5 ms with
the three-pattern demo (test 6: 9.6-9.8 ms, no hiccups heard), and waits over 6.5 ms went from ~40 to ~160 a
song once the arpeggio's per-tick work came in.

### After that

5. **Polish the page:** build a ready-to-flash `.hex` in the browser; send it to the board over WebSerial;
   mute/solo, copy/paste, transpose; a drawn-wave editor.
6. **Help** (Kuro, 11 Dec), for students who've never seen a tracker:
   - trackers explained: rows, channels, patterns, the order list, how time runs down the page;
   - hover help on every button and field;
   - the notes and the effects explained (what `C-4` means, what each effect code does), ideally with a
     little "hear it" button;
   - a library of example tunes to open, play and take apart. **Copyright, as for the band:** only
     out-of-copyright melodies (composer dead 70+ years, or traditional), arranged by us, and/or new tunes
     made with AI. Credit sources.
7. **Import `.mod` and `.xm` files** (Kuro, 11 Dec): open a ProTracker `.mod` or FastTracker `.xm`.
   - The notes and patterns mostly carry over; effects only where ours match (the rest dropped, with a list
     of what was dropped).
   - Their instruments are recorded samples, and the board has none. So the page plays each sample, and the
     student picks one of our waveform instruments (or a preset) to stand in for it.
   - Channels: mods often have more than 4; the student picks which 4 to keep (or the page suggests the
     busiest).
   - `band/tools/xm.py` already reads `.xm` files in Python: a guide for the JavaScript version.
   - Copyright: importing someone's mod to play with is fine for practice, but the example library (6) and
     anything shared stays out-of-copyright or our own.

### Done (the details and Kuro's words are in `NOTES.md`)

- **Phase 1, the sound (12 Dec):** tests 1-6 in `single/`. One micro:bit plays 4 voices cleanly on MicroPython
  v2.1.2: notes are exact loops started by a song clock, drums are one-shots, rows are timed in quarter-samples
  so the tempo never drifts. Test 6: 6.8 KB of sounds, 49 KB free. Kuro: "no hiccups, and it sounded good
  enough for now".
- **Phase 2, the song format and the player (12 Dec):** format version 1 (`single/docs/song_format.md`): our own
  text file that follows `.xm` (rows, `bpm` + `speed`, the full cell: note, instrument, volume, effect), kept in
  `song.py` as a string so python.microbit.org can open it. The player (`single/player/main.py`) reads it and
  plays notes, note-offs, instruments and the volume column. Kuro: "sounds good".
- **Fitting the board (12 Dec):** `single/tools/make_editor_copy.py` makes `single/player/editor/` (no comments,
  same line numbers) for python.microbit.org; `C:\bin\microbit_flash.py main.py song.py` strips comments itself
  when the files don't fit.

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
