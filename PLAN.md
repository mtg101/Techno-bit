# Techno:bit: the plan

What's next, in order. When a step is done, tick it here and note it in `NOTES.md`, which is the history of what
we decided and why; this file only looks forward.

Last updated: 12 December 2026.

---

## The focus now: one micro:bit plays a whole tune

Kuro (10 Dec): "This new idea is not for Makecode. Makdecode blocks/pythong/etc isn't going to work for mixing
multiple sounds." and "We're going to park the band version for now. The new focus is this single microbit
version."

**The idea:** one micro:bit V2 plays a full 4-channel tune on its own. A **MicroPython** program mixes the voices
in software and plays them through the built-in speaker. Later, students write songs in a tracker web page
(HTML, JavaScript, Web Audio) on GitHub Pages. It started as a plan drafted with another Claude (9 Dec); the parts
below are that plan, corrected against this project.

**What's different from the band:**
- MicroPython, not MakeCode, so the **Blocks rules don't apply** to this player. Students read it as Python text
  (e.g. in the editor at python.microbit.org).
- The sound is **mixed by us**: each voice's note for a step is drawn as a list of sound samples (an `AudioFrame`),
  the voices' frames are added together, scaled down so they don't clip, and played. About 7,800 samples a
  second, 8-bit, mono.
- **No recorded samples:** every sound is made by maths: square (with duty cycle), triangle, saw, noise, and
  hand-drawn single-cycle waves of about 32 points.

**Corrections to the drafted plan** (checked against the repo, 10 Dec):
- The band's rows are **eighth notes** (200 ms at 150 BPM), not 16ths. The draft's "64 rows of 16th notes" lasts
  exactly as long as our 32-row pattern (6.4 s), so its numbers still hold: a step is 100 ms, about 780 samples.
- Patterns were never cut from 64 rows to 32: they've been 32 rows since the first template. (The "64" in the
  notes is the order list's 64 slots.)
- The band boards run MakeCode, not MicroPython, so the MicroPython version, the free memory and `AudioFrame` all
  have to be found out from a new MicroPython test program.

**The tight spot is memory (RAM), more than speed.** The board has 128 KB of RAM but MicroPython's share (the heap)
is smaller. A whole pattern mixed in advance would be about 50 KB, so instead: mix one step at a time, and draw
each note's samples once and keep them (about 0.8 KB per note per voice).

### Phase 1: the player test (do this first: it decides how far the rest can go)

- [x] **One small MicroPython test file** that prints, on a real board (`single/test_1_board.py`; run on a
      board 12 Dec: v2.1.2, ~60 KB free, frames add and scale, mixing 4 voices the frame way takes ~3.5 ms per
      100 ms step, by hand ~71 ms; details in `NOTES.md`. Drawing time and gaps are left for the next test):
  - the MicroPython version;
  - whether `AudioFrame`s can be added (`+`) and scaled (`*`). (The source says yes, in every version, though
    it isn't documented; but a frame is always 32 samples, so we mix about 25 frames per step. Without it,
    mixing falls back to slow Python loops and maybe only 2-3 voices);
  - the free memory (`gc.mem_free()`) after the notes are drawn;
  - per step: how long drawing and mixing took, and whether there was a gap between steps.
- [x] **Which MicroPython to use: v2.1.2**, the newest release (Oct 2023). Done 10 Dec: `C:\bin\uflash.bat`
      runs our own `C:\bin\microbit_flash.py`, which flashes with v2.1.2 (uflash itself only puts a 2021 beta
      on); a board flashed from VS Code says `release='2.1.2'`.
- [x] 2 voices from a pattern written into the program (test 2, 12 Dec): steady, no gaps, but held notes
      "sounded like drums" (a click each step where a held note restarted its cycle).
- [x] Held notes without the click, and two voices on the same note without cancelling (12 Dec): loop points
      (test 3) and a phase table (test 4) didn't work; **exact loops + a song clock** (test 5) did: "sounds clean,
      no hiccups", 3 KB for 9 notes.
- [x] Feed `audio.play` from a generator, one frame at a time (tests 2-6).
- [x] Carry the remainder: steps of 24 or 25 frames, counted in quarter-samples, so the tempo never drifts.
- [x] **Pass (12 Dec): 64 sixteenth-note rows at 150 BPM, 4 voices, no gaps on a real board, memory to spare.**
      Test 6 (`single/test_6_four_voices.py`): lead, bass, harmony and drums (one-shot kick, snare, hat); 6.8 KB
      of sounds, 49 KB free. Kuro: "no hiccups, and it sounded good enough for now".
      To watch: the memory clear-outs (one every ~1.3 s) make one frame up to 8.8 ms late; the speaker's frames
      in hand cover that now, but a busier song could tip it over. The fix if so: small clear-outs of our own
      at safe moments.

### Later phases (only once phase 1 passes)

2. **Song format:** one versioned file (BPM, order list, patterns, instruments, a message). **Decided 12 Dec: our
   own text file** that reads like a tracker (one row per line, time down the page), not `.xm`; the tracker page
   converts `.xm` and `.mod` into it (phase 8). Next:
   - [x] Check python.microbit.org (12 Dec, from its source): a `song.txt` is added and flashed, but only `.py`
         files open in the editor. So the song lives in **`song.py`**, as text in a string (`SONG = """..."""`):
         readable in the editor, and the player reads it line by line instead of importing it.
   - [x] Draft the format: `single/docs/song_format.md` (12 Dec).
   - [x] Kuro settled the 4 questions (12 Dec): symbols as in `.xm` (`...`, `===`), row numbers, volume 0-64,
         every row written out in full. Format version 1 agreed.
   - [x] **A player that reads `song.py`** (12 Dec): `single/player/main.py` + `single/player/song.py` (the format
         doc's example). On the PC it matches test 6 sample for sample (with the same loudness and drum seed);
         a small test song checked the volume column, duty, short patterns, `restart` and effect counting. On
         the board: reads and draws in 1.1 s, 47.6 KB free, round the song twice with no slow frame over 4.5 ms.
         Kuro: "sounds good".
   - [x] **Flash the player and a song in one go** (12 Dec): `C:\bin\microbit_flash.py main.py song.py` takes
         several files and strips comments from all the `.py` files when they don't fit together (before, it
         only stripped when `main.py` alone didn't fit). Copy in the breadboard project's `tools/windows/`.
   - [x] **Fit the board from python.microbit.org** (12 Dec, Kuro chose (a)): `single/tools/make_editor_copy.py`
         makes `single/player/editor/` (the player without comments, line numbers kept, + the song): 81% of the
         20 KB. `--check` says if it's out of date: run it after any change to the player. (python.microbit.org
         doesn't take comments out itself: no minify step in its source; files that don't fit end in a "failed
         to build hex" error.) If songs get too big later: they could drop their lining-up spaces on the board.
   - [x] Follow `.xm` in most cases (Kuro, 12 Dec): rows per pattern (1-256), `bpm` + `speed`, `restart`,
         notes C-0 to B-7, and the full cell: note, instrument, volume, effect (effects played later).
   - [ ] Song size: ~4.4 KB a 64-row pattern with full cells, so only ~3 different patterns fit beside the
         player in ~20 KB. Watch it with real songs. If too tight: a smaller player file (no comments on the
         board), or the tracker page also saves a packed copy for the board.
3. **Tracker web page (GitHub Pages):** a grid of 4 channels x 64 rows, tracker keyboard, order list, BPM; a
   preview that sounds like the board (a JavaScript copy of the player: same sample rate, bit depth and mixing);
   download the song and the program; a meter that warns when a song won't fit in memory.
4. **Instruments:** preset shapes, then a drawn-wave editor; envelopes (volume, pitch, arpeggio, duty cycle).
   **Presets** (Kuro, 11 Dec), so a song can start without designing sounds:
   - drum kits: a basic kick, snare, hats, crash, etc. set or two, made from noise and pitch drops;
   - melody instruments named after real ones (trumpet, piano, guitar, etc.) "even if they're not very like
     it": each one a waveform plus envelopes that hints at it (a piano's fast fade, a trumpet's swell).
   - Both lists are only examples: there'll be many more drums and instruments than these.
5. **Effects:** the cheap ones first (arpeggio, set volume, volume slide, pitch slide, note cut/delay, jump,
   break, tempo). Effects that change smoothly from row to row (vibrato, slide to note) may be too slow.
6. **Polish:** build a ready-to-flash `.hex` in the browser; send it to the board over WebSerial; mute/solo,
   copy/paste, transpose.
7. **Help** (Kuro, 11 Dec), for students who've never seen a tracker:
   - trackers explained: rows, channels, patterns, the order list, how time runs down the page;
   - hover help on every button and field;
   - the notes and the effects explained (what `C-4` means, what each effect code does), ideally with a
     little "hear it" button;
   - a library of example tunes to open, play and take apart. **Copyright, as for the band:** only
     out-of-copyright melodies (composer dead 70+ years, or traditional), arranged by us, and/or new tunes
     made with AI. Credit sources.
8. **Import `.mod` and `.xm` files** (Kuro, 11 Dec): open a ProTracker `.mod` or FastTracker `.xm`.
   - The notes and patterns mostly carry over; effects only where ours match (the rest dropped, with a list
     of what was dropped).
   - Their instruments are recorded samples, and the board has none. So the page plays each sample, and the
     student picks one of our waveform instruments (or a preset) to stand in for it.
   - Channels: mods often have more than 4; the student picks which 4 to keep (or the page suggests the
     busiest).
   - `band/tools/xm.py` already reads `.xm` files in Python: a guide for the JavaScript version.
   - Copyright: importing someone's mod to play with is fine for practice, but the example library (7) and
     anything shared stays out-of-copyright or our own.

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
