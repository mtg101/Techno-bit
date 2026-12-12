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

1. [ ] **Try Send to micro:bit and Download .hex on a board** (Kuro): pair once, send, send again after a
   change (quicker: only what changed), and copy a downloaded `.hex` onto the drive. Online once pushed.
2. [ ] **Louder, with hardware:** the speaker is already as loud as it gets (tested 12 Dec). The sound also goes
   out on pin 0: try a powered speaker or an amplifier board there, and note what works for the club.

**To watch:** the memory clear-outs (one every ~1.3 s) make one frame a few milliseconds late. The speaker's
frames in hand cover that so far (the longest gap between frames, 9.8 ms with instruments, is about what test 6 had
with no hiccups), but a busier song could tip it over. The fix if so: small clear-outs of our own at safe moments.
Measured on a board (12 Dec, with instruments): a tick's work averages 0.9 ms of its 16.7 ms, at most 4 ms; the
song plays in exact real time. (The count of "waits over 6.5 ms" isn't a sign of lateness: the speaker asks for
frames unevenly, which showed even in test 2.)

### After that

- **Parked (12 Dec, Kuro: "park pitch slides, sort out instruments and test song"):** pitch slides (`1` up, `2`
  down, `3` slide to a note), the last effects. A sliding note's pitch changes every tick, so it needs a new loop
  drawn as it moves, which may be too slow for the board: a test of its own first.

4. **Polish the page:** mute/solo, copy/paste, transpose; a drawn-wave editor.
5. **Help** (Kuro, 11 Dec), for students who've never seen a tracker:
   - trackers explained: rows, channels, patterns, the order list, how time runs down the page;
   - hover help on every button and field;
   - the notes and the effects explained (what `C-4` means, what each effect code does), ideally with a
     little "hear it" button;
   - a library of example tunes to open, play and take apart. **Copyright, as for the band:** only
     out-of-copyright melodies (composer dead 70+ years, or traditional), arranged by us, and/or new tunes
     made with AI. Credit sources.
6. **Import `.mod` and `.xm` files** (Kuro, 11 Dec): open a ProTracker `.mod` or FastTracker `.xm`.
   - The notes and patterns mostly carry over; effects only where ours match (the rest dropped, with a list
     of what was dropped).
   - Their instruments are recorded samples, and the board has none. So the page plays each sample, and the
     student picks one of our waveform instruments (or a preset) to stand in for it.
   - Channels: mods often have more than 4; the student picks which 4 to keep (or the page suggests the
     busiest).
   - `band/tools/xm.py` already reads `.xm` files in Python: a guide for the JavaScript version.
   - Copyright: importing someone's mod to play with is fine for practice, but the example library (5) and
     anything shared stays out-of-copyright or our own.

### Done (the details and Kuro's words are in `NOTES.md`)

- **The page puts the song on a micro:bit (12 Dec):** **Send to micro:bit** (WebUSB, Chrome and Edge: pair once, as
  MakeCode does) and **Download .hex** (any browser). The hex is MicroPython v2.1.2 + main.py + song.bin, the same
  byte for byte as `microbit_flash.py` makes. Libraries: the micro:bit Foundation's, in `tracker/lib/`.

- **The tracker on GitHub Pages (12 Dec):** https://mtg101.github.io/Techno-bit/tracker/ (Kuro: "yes put it on github pages"). Served
  from `main` as the files are (`.nojekyll`), so a push updates it.

- **Kuro tried the tracker (12 Dec):** "ok so that rocks - tracker works". Then, from Kuro: the grid follows the
  music as it plays; the Examples menu (five 64-row old-school tracks: Korobeiniki and Canon arranged from the
  band's notes, and three new tunes). Starfield played on a board. Loudness: the speaker is at its limit already,
  so the player stays as it is.

- **The tracker page, first version (12 Dec):** `tracker/`, opened straight from disk. Kuro: "i just need a
  tracker as... tracks, instruments, sets of instruments, fx, etc", "can you just get to mvp please".
  - **Tracks:** 4 tracks, tracker keys for notes (by key position, any keyboard layout), typing into the
    instrument, volume and effect columns, insert/delete rows, copy/paste a track, undo/redo, mute.
  - **Order list:** repeat, remove, change a position's pattern, new and copied patterns, rows, restart.
  - **Instruments:** edit the wave (square and duty, triangle, saw, noise, drawn with the mouse) and the
    volume, pitch and duty envelopes (typed, drawn as bars), and hear them.
  - **Sets of instruments:** basic drums, the band's sounds, melody (piano-, trumpet-, guitar-ish, organ,
    flute, bell, strings, chords...), bass, game sounds.
  - **Effects:** each one explained under the grid as the cursor reaches it, and a table.
  - **Play:** song, pattern (round and round) or from the cursor, with the row followed on screen.
  - **Save and open:** `song.py`, `song.bin` and the player (`main.py`); a meter for file space and memory.
  - **Examples menu:** five 64-row old-school tracks: Korobeiniki and Canon (arranged from the band's notes),
    Neon Grid, Pixel Quest, Starfield (new tunes).
  - **Exact:** `song.js` makes the same `song.bin` as `compile_song.py` and `player.js` the same samples as the
    player, for every song (`single/tools/check_tracker.py`).

- **Phase 1, the sound (12 Dec):** tests 1-6 in `single/`. One micro:bit plays 4 voices cleanly on MicroPython
  v2.1.2: notes are exact loops started by a song clock, drums are one-shots, rows are timed in quarter-samples
  so the tempo never drifts. Test 6: 6.8 KB of sounds, 49 KB free. Kuro: "no hiccups, and it sounded good
  enough for now".
- **Phase 2, the song format and the player (12 Dec):** format version 1 (`single/docs/song_format.md`): our own
  text file that follows `.xm` (rows, `bpm` + `speed`, the full cell: note, instrument, volume, effect), kept in
  `song.py` as a string so python.microbit.org can open it. The player (`single/player/main.py`) reads it and
  plays notes, note-offs, instruments and the volume column. Kuro: "sounds good".
- **Effects (12 Dec), all but the pitch slides:** the player counts ticks (`speed` a row), as `.xm` does, and
  plays `0` arpeggio, `A` volume slide, `B` jump, `C` set volume, `D` pattern break, `F` speed/bpm, `EC` note cut,
  `ED` note delay. Each checked with its own test song on the PC, then heard on a board. Kuro: "sounds good",
  "yeah sound good".
- **Instruments from the song (12 Dec), format version 2:** each instrument is a wave (square with a duty,
  triangle, saw, noise, or drawn with up to 32 numbers from 0 to 15) and volume, pitch (whole semitones) and duty
  envelopes, one number a tick, with an optional loop. The player has no sounds built in: it draws every loop an
  instrument can need before the song starts, and each tick picks the loop and the volume. Squares at full volume
  play exactly as before; on a board a tick's work averages 0.9 ms of its 16.7. Listening test 6, old drums
  against new: Kuro "can't really tell the difference".
- **A real song (12 Dec):** `single/songs/korobeiniki.py`, the band's Korobeiniki tracks 1-4 (16 patterns, a
  64-step order list, ~7 minutes), made by `single/tools/band_to_song.py`, with the band's ten sounds as
  instruments. 5.3 KB compiled. It plays on a board (Kuro: "it's playing music") once the sounds were made
  smaller (loops chosen by pitch error, one shared noise loop: 21 -> 13 KB) and a flasher bug that changed bytes
  in `song.bin` was fixed.
- **Fitting the board (12 Dec):** songs are compiled: `single/tools/compile_song.py` checks `song.py` and packs it
  into `song.bin` as `.xm` packs patterns (~0.5 KB a 64-row pattern instead of 4.4), and the player reads
  `song.bin`. The player goes on the board without comments and indented with tabs: `single/tools/
  make_editor_copy.py` makes `single/player/editor/` for python.microbit.org, and `C:\bin\microbit_flash.py
  main.py song.bin` does the same by itself when files don't fit. Player + example song: 58% of the 20 KB.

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
