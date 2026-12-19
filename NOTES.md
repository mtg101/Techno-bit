# Techno:bit notes

A running record of what we have decided and what is left to do. Claude keeps this file at `NOTES.md`
(until 3 Dec 2026 it was `planning/NOTES.md`; older entries talk about drafts in `planning/` and "promoting").
The instructions for Claude Code are in `CLAUDE.md`.

Last updated: 12 December 2026.

---

## Summary: where we are (12 Dec)

**12 Dec: phase 1 passes.** One micro:bit plays 4 voices (lead, bass, harmony, drums) cleanly: notes are
**exact loops** (a short run of samples holding a whole number of cycles), started by a **song clock** (so two
voices on the same note never cancel), drums are one-shots; tests 1-6 in `single/`. Details below, from
"Test 1 run on a board".

**12 Dec: song format v2, the player, effects, compiled songs.** Songs are written in our own text format that
follows `.xm` (`single/docs/song_format.md`), in `song.py`: the master copy. Each song describes its own
instruments (version 2): a wave and volume/pitch/duty envelopes, one number a tick; the player has no sounds
built in. `single/tools/compile_song.py` checks the song and packs it into `song.bin` (about a tenth of the size),
which `single/player/main.py` reads and plays on a board, with all the effects but the pitch slides (parked). On
the board the player loses its comments and is tab-indented (`single/player/editor/`, or our flasher does it):
player + a song ~61% of the 20 KB of files. Korobeiniki (from the band) is the first whole song, and plays.

**12 Dec: the tracker page, first version.** `tracker/index.html`: a tracker in the browser (tracks, order list,
instruments with an editor, sets of instruments, effects explained, play, save and open, a meter). Its sound and
its `song.bin` are exactly the player's and the compiler's (`single/tools/check_tracker.py`). Online on GitHub
Pages (https://mtg101.github.io/Techno-bit/tracker/); opens with Korobeiniki. It puts the song on a micro:bit
itself: **Send to micro:bit** (WebUSB, pair once) or **Download .hex**, with the micro:bit Foundation's libraries
(`tracker/lib/`): tried on a board, it works. No amps (13 Dec), but a clip-on speaker on pin 0 for volume: wiring in `single/README.md` (13 Dec). Polish (solo, select/copy/transpose) and a Help guide with hear-it
buttons (13 Dec). Import of `.mod`/`.xm` files: the music, and a stand-in from our instruments for each sample, with its pitch
measured (13 Dec). On the board, A pauses and B stops or starts again (13 Dec). Six winter songs in the examples (Christmas,
Hanukkah, skating), for the CCC course's week 6 (13 Dec). A "Show me" guide in the tracker (13 Dec). The
player keeps patterns packed: 6-7 KB more memory free; the tracker's copy of it is shortened: songs get ~12 KB
of file space, was ~7 (13 Dec). Import gets a first step and four CityXen songs to try (13 Dec). An OLED
screen showing the song (optional, 13 Dec): `single/player/oled.py`, drawn between sound frames: the tracker
view, level bars, a beat flash, the logo switching; only the effects picked go on the board (six ready-made
shortened copies); the tracker has an OLED option with a pretend screen that draws the same dots
(`tools/check_oled.py`). **Share…** takes a song home: the
whole song inside a link, shown as a QR code for a phone (13 Dec). Five OLED effects, one at a time: tracker view, bars, notes, waves,
scope (13 Dec). An LED strip on pin 1 (optional, 17 Dec): `single/player/strip.py`, a level meter, a note
rainbow or track lights, chosen in the tracker with a pretend strip (`tools/check_strip.py`); one extra at a time
(the OLED or the strip), as both together began to stutter on a long play. Next: in `PLAN.md`.

**New focus: one micro:bit plays a whole tune; the band is parked (10 Dec).** Kuro brought a plan drafted
with another Claude (9 Dec, "Techno:bit single-board tracker plan"): one micro:bit V2 mixes 4 voices in
MicroPython and plays them through its speaker, and later a tracker web page on GitHub Pages for students to write
songs. Kuro: "This new idea is not for Makecode. Makdecode blocks/pythong/etc isn't going to work for mixing
multiple sounds." and "We're going to park the band version for now. The new focus is this single microbit
version."
- Checked the draft's open questions against the repo: the band's rows are eighth notes (200 ms), not 16ths, but
  a 32-row pattern lasts the same 6.4 s as the draft's 64 sixteenths, so its budget numbers hold; patterns were
  never cut from 64 rows to 32 (the "64" in these notes is the order list's slots); the band boards run MakeCode,
  so the MicroPython version, free heap and `AudioFrame` adding have to be found with a new test program.
- `PLAN.md` rewritten: the single-board player first (phase 1 = a MicroPython test on a real board; later phases
  only if it passes); the tune-making app, NeoPixel strips and other band ideas moved under "Parked".
- `CLAUDE.md`: the Blocks rules are for the band programs only; "Where things stand" updated.
- The six band tunes, programs and hexes are unchanged and still work.
- **One folder per version.** Kuro: "It would be good to tidy things up so we have one band folder, with wall
  the band stuff in (mods, tools, programs, hex, etc) and then a new single folder for this new version". Moved
  with `git mv` (26 renames): `docs/ hex/ media/ mods/ programs/ tools/` and the student guide `README.md` into
  `band/`. A new short top-level `README.md` (the GitHub front page) points to both versions; `single/README.md`
  says what the new version is. `CLAUDE.md`, `PLAN.md`, `NOTES.md` stay at the top (they cover both); their paths
  updated, and the tools now run from `band/` (`cd band`). The tools find their defaults from where they sit, so
  no code changed. Checked: all six tunes pass `check_tune.py` (the same kept warnings as before), rebuild byte
  for byte, and pass the pretend micro:bit; `xm_to_program.py` with its defaults, run from the top folder, writes
  to `band/programs/` (Korobeiniki rebuilt in place: no change); all 34 doc links work. Older entries below use
  the old paths (`mods/`, `tools/` ...): they're history, so left as they were.
- **Phase 1, test 1 written: `single/test_1_board.py`** (Kuro: "yes, start the phase 1 test program"). No
  sound yet: prints the MicroPython version, free memory, what `AudioFrame` can do, and how long plain Python takes
  to mix 4 voices for one 100 ms step. The official v2 audio docs (microbit-micropython.readthedocs.io, v2-docs)
  only describe the original `AudioFrame`: 32 unsigned samples (0-255) at a fixed 7812.5 Hz, `copyfrom()` and
  nothing else, and no version number for newer features. So the test *tries* the newer ones
  (`AudioFrame(duration=...)`, `get_rate()`, `+`, `-`, `*`) inside `try:` and reports yes/no. Checked: it parses;
  no f-strings (older MicroPython may not have them). Not yet run on a board.
- **Flashing from VS Code, and what MicroPython really has.** Kuro: "here in VSCode I can flash MicroPython to
  microbits - we've done it in other project like our breadboard one". The breadboard project's notes: the VS Code
  extension (PhonicCanine's micro:bit, 0.3.1) flashes the open file by running `uflash`, through `.bat` files in
  `C:\bin`, and **`uflash` always puts the 2021 beta MicroPython (v2.0.0-beta.5) on**; `-r <hex>` picks another.
  Checked on GitHub (microbit-foundation/micropython-microbit-v2): the newest release is **v2.1.2 (Oct 2023)**;
  there is no v2.2. In the source (`src/codal_port/modaudio.c`, the same in beta.5, v2.1.2 and the latest code):
  `AudioFrame` **does** add, subtract and scale (`+ - * += -= *=`, undocumented), with 128 as silence and
  results capped at 0-255; but a frame is **always 32 samples** (about 4 ms) at a fixed 7812.5 Hz. So the mixing
  plan becomes: 32 samples at a time, about 25 frames per 100 ms step, copy voice 1 then `+=` the others (in place,
  so no new frames fill the memory). Test 1 now times exactly that. The PC has `uflash` 2.0.0 and `pyserial` 3.5,
  so Claude can flash a board and read its serial output directly (no window); no micro:bit was plugged in yet.
- **Our own flashing script, for MicroPython v2.1.2.** Kuro flashed from VS Code; over USB the board said
  `release='2.0.0-beta.5'` (2021). `uflash -r` turned out not to work at all in uflash 2.0.0 ("The 'runtime' flag
  is no longer supported"), and nothing maintained replaces uflash (the Foundation's own tool is the browser
  editor). Kuro picked writing our own: `C:\bin\microbit_flash.py` reads the file system's place from
  MicroPython's layout table (v2.1.2: 0x6D000-0x73000, the last 4 KB a scratch page, as uflash assumed), packs
  the program as `main.py` as uflash does, and copies the hex onto the MICROBIT drive; V2 only ("all mine and the
  clubs are v2s"). `C:\bin\uflash.bat` now calls it (the old line kept as a comment), so the extension's Build
  uses it. Checked without a board: `strips.py` reads back byte for byte; the same file system as uflash for 300
  sizes; checksums right. The checks caught a bug first: past 0x70000 the hex needs a new address line, which
  the first draft missed (programs over ~12 KB would have landed on MicroPython). Copies of the `.bat` and script
  are in the breadboard project's `tools/windows/` (Kuro: "option 1 for now"), with its README, devlog and
  plan updated, and a parked idea there: a repo of their own for the PC's micro:bit tools.
  **Tried on the board:** Kuro: "i flashed from the breadboard project and it works". Over USB the board said
  `release='2.1.2'` (built 2023-10-30), holding one file, `main.py`, 8,186 characters (= `strips.py`).
- **The laptop set up the same as the desktop (11 Dec).** On the laptop the extension found a plain
  `uflash.bat` (`py -m uflash`) in `%USERPROFILE%\.local\bin`, so it would have flashed the 2021 beta. Kuro:
  "go with option A and keep things consistent across devices". The breadboard project was 6 commits behind; a
  local README edit (one line, about `.local\bin`) was stashed first, as the pull rewrote the same line, then
  pulled (fast-forward). Following its README's "On a new PC" steps: made `C:\bin`, copied in `uflash.bat`,
  `ufs.bat` and `microbit_flash.py` from `tools/windows/`, downloaded `micropython-microbit-v2.1.2.hex` from the
  GitHub release (1,239,726 bytes, the release's size), added `C:\bin` to the end of the user PATH (kept as an
  expandable string). The old `.bat` files went to `_to_delete/laptop_.local_bin/`. Checked without a board: a
  fresh PATH finds `C:\bin\uflash.bat` and `ufs.bat`; a test program builds into a v2.1.2 hex. The stash was
  then dropped (Kuro: "yes, drop the stash"): the README's `C:\bin` now holds for both PCs. **Tried on the
  board** after a VS Code restart: `uflash` on a test program said "Flashed OK"; over USB the board said
  `release='2.1.2'` (built 2023-10-30), holding one file, `main.py`. Then through the extension's Build, Kuro:
  "I reflashed the microbit with the oled.py from breadboard and it worked".
- **Test 1 run on a board (12 Dec).** Kuro: "yes, flash it and read the results". Claude flashed
  `single/test_1_board.py` with `C:\bin\microbit_flash.py` (drive F:, "Flashed OK"), then read the output over
  USB serial (COM10), using Ctrl-C + Ctrl-D to run it again. The board drops characters from its serial text, so it
  was run 3 times and read across the runs (every number agreed). Results:
  - MicroPython **2.1.2** (built 2023-10-30, MicroPython v1.18 underneath).
  - Memory: **60,576 bytes free** at the start (4,064 used); 55,696 at the end.
  - `AudioFrame`: always **32 samples**; no `duration=` and no `get_rate()` (as the source said).
    `a + b` = 172, `a - b` = 228, `a * 0.5` = 164 for a = 200, b = 100: exactly as the source said (distance
    from 128, capped 0-255). So `+` **doesn't divide**: the voices must be drawn quiet enough (or scaled) that 4
    added together don't clip.
  - Mixing 4 voices the frame way (copy + 3 `+=`, 25 frames): **about 3.3-3.8 ms per 100 ms step**, about 0.13-0.15
    ms per frame (one is needed every 4.1 ms). Plenty of room.
  - Mixing by hand in plain Python: **about 71 ms per step**. Most of the step, before drawing anything: too slow.
  - So the frame way is the way. Not measured yet: how long drawing a note's samples takes, and whether steps
    play without a gap (needs sound: the next test).
- **Test 2, two voices with sound (12 Dec): `single/test_2_two_voices.py`.** Kuro: "yes, write it and flash it
  when done". The first 4 bars of Korobeiniki (traditional), 64 sixteenth steps at 150 BPM, played twice: a square
  lead and a pumping octave bass, each drawn once as 25 frames (800 samples) at 128 +- 60, so two never clip.
  Mixed per frame (copy lead, `+=` bass) into two output frames used in turn, handed to `audio.play` by a
  generator; the step length kept exact by counting quarter-samples (3125 a step, 128 a frame: 24 or 25 frames).
  Results on the board (serial clean this time):
  - 8 notes drawn in 248 ms (about 31 ms a note), using 11,776 bytes; 47,152 free after.
  - 3,125 frames played: exactly right (128 steps x 781.25 samples / 32). Playing took 12,719 ms for a 12.8 s
    tune: `audio.play` probably returns while the last frames are still in its buffer (not checked).
  - Longest time making a frame: 0.65 ms (of 4.1 ms). Longest wait between the speaker's asks: 7.1 ms; more than
    one frame's 4.1 ms, but frames are buffered, so not necessarily a gap: the ears decide. ~1.3 KB was allocated
    while playing (probably a `range` per step), so a garbage collection may be behind that 7.1 ms.
  - Run again: the same numbers (7.1 ms longest wait again, so something regular, not a one-off).
  - Kuro listened: "beat steady, no stutter or gaps, clicks? don't think so - just sounded like drums during the
    long notes". The "drums" are probably the expected clicks: a held note restarts its cycle every step
    (100 ms), and a tick 10 times a second sounds like a hi-hat. To confirm by ear and fix (see `PLAN.md`).
- **Test 3, loop points for held notes (12 Dec): `single/test_3_held_notes.py`.** Kuro: "yes, write test 3 and
  flash it". Plays the 4 bars twice the old way (LEDs "1"), then twice with held notes carrying on and looping
  back at a loop point (LEDs "2"). The playing loop now uses `while`, not `range()`.
  - Memory used while playing: **160 bytes** (test 2: ~1.3 KB). But the longest wait between the speaker's asks
    is still ~7.2 ms, so that wasn't garbage collection: it's in the audio system, and Kuro heard no gaps.
  - First run: the closest loop point, any length. B4 picked frame 24, a 1-frame loop: a 2.2% jump 244 times a
    second, so it would be out of tune. Changed to loops of at least 8 frames (`LOOP_MIN`): then B4 is 18.3% off,
    D5 5.7%, E3 7.7% (E4, C5, E5 0.1-0.2%).
  - Worked out on the PC for every note C3-B6: with 25 frames, many notes have no good loop point. A clean loop
    (within 1%) needs 25 frames for 15 notes, but 60-90 frames (~3-4 KB each) for many others, and never for D3,
    F3, C6. The trouble is a frame is always 32 samples: notes whose cycle nearly fits a frame a whole number of
    times (B4 is 2.02 cycles a frame) have frame starts that hardly move through the cycle.
  - So loop points look like the wrong tool here. The idea to try next: a **phase table** (see `PLAN.md`).
- **Test 4, the phase table (12 Dec): `single/test_4_phase_table.py`.** Kuro: "yes, write test 4 with the phase
  table and flash it". Each note is drawn as one frame per starting phase, about one per sample in its cycle
  (at most 32: E3 and A3 get 32, E5 12, F#5 11). Each voice keeps its phase (0-65535) and moves it on by
  `step x 32` every frame; the frame played is the one starting nearest the phase. Parts: 1 = the old way, 2 = the
  phase table, 3 = B4, D5, F#5 held 1.6 s each over a held E3.
  - Simulated on the PC first, for every note C3-B6 over 2 s: the wave's edges land on average less than half a
    sample from a perfect square wave's (worst 0.49, D3), and the error doesn't grow.
  - On the board: 9 notes in 222 ms, **10,016 bytes** (test 3: 11,904 for 8), 47,552 free; frames made in at most
    0.86 ms; 176 bytes used while playing; frame counts exact. The ~7.1 ms longest wait is still there in every part.
  - Serial: right after flashing, one read got only "soft reboot" and then the port went silent (not even Ctrl-C);
    flashing again and reading from boot got everything. Unexplained; the program itself is fine.
  - Kuro listened: "2 sounded better than 1 but had a could of glithces, 3 was just noise"; then, after a replay:
    "first pattern is fine, when it repeast it glitches... end of 2nd bar and of 4th?"
  - Part 3 rendered on the PC exactly as the board makes it, against a perfect square wave at 7,812.5 Hz: the
    phase table's difference is 13-19% of the signal for B4, D5, F#5 and 6% for E3. The table's frames start up to
    half a step from the true phase, so edges wobble by about a sample, in a pattern repeating 244 times a second.
    Two WAVs made for Kuro to compare (table vs perfect), in Claude's scratchpad (not kept).
  - Part 2 (both passes) rendered on the PC: the end of bar 2 (steps 30-31) is identical in both passes; the end
    of bar 4 (step 62, held lead A4 + struck bass A4) is a little louder in pass 2, not cancelled. So the maths
    gives no glitch there.
  - The board now writes down each long wait (pass, step). Waits of 5-6 ms are normal: the speaker's asks come
    unevenly and average 4.1 ms. Over 6.5 ms (`LONG_WAIT`): about 20 a part, scattered evenly through both passes
    and all three parts, never over 7.2 ms, nothing special at the end of bars 2 and 4. So the waits don't explain
    the glitches either.
  - Kuro on the PC WAVs: table "jarring - not nice to listen to"; perfect "rough but i get it"; part 2 rendered on
    the PC "has the glitches i heard in it". So the glitches come from the maths, not the board. But per step the
    two passes are equally wrong (1,295 wrong lead samples in each), so nothing happens only in pass 2: most
    likely the glitches are the table's roughness on held notes, noticed more the second time.
  - Why the table is so bad with square waves: a frame starting a fraction of a sample off puts samples on the
    wrong side of the wave's jump, each wrong by the wave's full height. A smoother wave suffers far less.
  - Five versions rendered on the PC for Kuro to compare (part 2 then part 3): A square perfect, B square table
    (now), C square table with twice the frames, D "soft" square (only the harmonics under half the sample rate,
    "band-limited") perfect, E soft square table. Difference from their own perfect version: B 11.7%, C 5.3%
    (double memory), E 3.7% (same memory as B).
  - Kuro: "all the non perfect ones gltich in the same way". So the glitches are the phase table itself: its error
    isn't random but rises and falls in the same pattern inside every note (e.g. always worst at frame 17 of a
    bass A4), whatever the wave or the number of frames. The phase table is dropped.
  - **New idea: exact loops.** Per note, find a short run of samples holding almost exactly a whole number of
    cycles (A4: 71 samples = 3.999 cycles), store it plus 32 more samples, and read each frame from a position
    that moves on 32 and wraps at the loop's end. On the PC: every note tried loops within 0.3% of a cycle, pitch
    within 1.6 cents (C3, the worst), at most ~270 bytes a note. Rendered F (hard square) and G (soft square) for
    Kuro. To check on the board: can `AudioFrame.copyfrom` read from a `memoryview` at a position, and without
    making garbage.
  - Kuro: "i'm only half paying attention here as I work on the CCp porjetc - so show me tests as a local webpage
    or something". The listening test is now one local page (players, questions, a copy-answers button).
  - Kuro: "wait up - the perfects have the gltch too". So a "find the glitch" page: play a version, press
    Glitch! (or G); it shows live which pass/bar/step is playing and notes it. Kuro's presses, all versions:
    pass 2, bar 2 around step 4 and bar 4 around steps 12-15 ("F wasn't as glitchy as the others").
  - **Found: two voices on the same note cancelling.** Pass 2, step 18: the lead holds A4 and the bass strikes A4
    exactly half a cycle out, so they cancel: loudness 15 instead of 74. Pass 1 is fine because steps alternate
    24 and 25 frames, and in pass 2 that falls one frame differently (32 samples = 1.8 cycles of A4), so the
    same two notes meet at a different point in their cycles. Not the phase table at all: every version had it.
  - **Fix: a song clock.** Every note starts where it would be if it had been playing since the song began
    (with exact loops: position = samples so far in the song, mod the loop length). Two voices on the same note
    are then always in step and add up; octaves line up too. On the PC (H): steps 18, 58, 62 equally loud in both
    passes (120 = two voices), and no sounding step quieter than one voice (60).
  - Kuro's second round of presses: ~8.7 s and ~12.25 s. Allowing ~0.45 s reaction time, both glitches match:
    pass 2 step 18 (8.2 s, loudness 15 instead of 74) and **step 54** (11.8 s, the same: lead holding A4, bass
    striking A4, loudness 15 instead of 74). In H both are 120 in both passes.
  - Kuro on H: "h sounds clean".
- **Test 5, exact loops + song clock on the board (12 Dec): `single/test_5_exact_loops.py`.** Each note: the
  loop length (32-400 samples) closest to a whole number of cycles, drawn with whole-number maths (sample i is high
  when `(i x cycles) % length` is in the first half), 32 extra samples on the end; read each frame with
  `copyfrom(memoryview[at:at+32])`; the bass goes through a spare frame because `+=` needs a frame. Checked on the
  PC first with a pretend `audio` module: part 1 is H, sample for sample (100,000 samples).
  On the board:
  - `copyfrom` takes a memoryview slice and copies the right samples.
  - 9 notes in 249 ms using **3,120 bytes** (phase table: 10,016); 53,136 free.
  - But each slice is a new 32-byte object: 2 a frame = ~15.6 KB of garbage a second, so MicroPython clears it
    out by itself every ~3.4 s. A clear-out took 2.4 ms in the quick check; while playing, 4 frames in part 1
    took over 2 ms, the worst **6.8 ms** (a frame lasts 4.1 ms), with the longest wait 8.1 ms. Might be audible
    as a hiccup every few seconds: waiting for Kuro's ears.
  - Run again: the same (4 slow frames in part 1, worst 6.7 ms). Kuro: "sounds clean, no hiccups". So the
    speaker's few frames in hand cover a clear-out. **Holding notes is solved: exact loops + song clock.** With 4
    voices there'll be twice the garbage (clear-outs every ~1.7 s) and more work per frame: to watch.
- **Test 6, four voices with drums (12 Dec): `single/test_6_four_voices.py`.** Kuro: "with drums, write test 6
  and flash it". Lead (38), bass (38), harmony stabs on the off-beats (20: G4, E4, G#4, E4, checked against the
  melody for semitone rubs), drums (28): 124 together, so no clipping. Drums are one-shots drawn once: kick = a
  square wave falling 180 -> 45 Hz over 0.12 s, fading; snare = 0.1 s of fading noise; hat = 0.04 s. Kick on
  the beats, snare on 2 and 4, hats on the off-beats. The four voices are mixed in a `while` loop (voice 0
  copied, 1-3 through a spare frame and `+=`). On the PC (pretend `audio`): 3,125 frames, no clipping (10-249).
  On the board:
  - 15 sounds drawn in 852 ms using 6,784 bytes; 49,376 free.
  - 10 frames over 2.5 ms (the clear-outs, about one every 1.3 s), the worst **8.8 ms**; longest wait 9.6-9.8 ms.
    Worse than test 5 (6.8 ms): waiting for Kuro's ears.
  - The serial went silent again right after flashing (as in test 4); flashing again and reading from the start
    worked, and after that a restart over serial worked too.
  - Kuro: "no hiccups, and it sounded good enough for now". **Phase 1 passes** (64 sixteenth-note rows at 150
    BPM, 4 voices, no gaps on a real board, memory to spare). Next: phase 2, the song format.
  - Committed and pushed (Kuro: "commit and sync"): `0835df5`. GitHub security protections checked: all the free
    ones on.
- **Song format: our own text file (12 Dec).** Options laid out: keep `.xm` (OpenMPT, but binary and its
  instruments are recordings, so ours wouldn't fit well), our own text file (students can read it; ~16 KB for 16
  patterns), our own binary (~4 KB, unreadable). Kuro: "yes text file - the web page tracker we are planning has
  plans for importing xm and protracker files already, so it can convert them to our test format the studetns can
  read". Open: whether python.microbit.org can load a non-Python file; song size on the board's ~20 KB.
- **python.microbit.org and non-Python files (12 Dec)**, from the editor's source (python-editor-v3 on GitHub):
  `project-import.tsx` only treats `.hex` and `.mpy` specially, so a `song.txt` is added to the project; `fs.ts`
  builds the flashed data and the saved hex from every file (cap: `commonFsSize = 20 * 1024`, all files
  together); but `project-utils.ts` has `isEditableFile = isPythonFile` ("For now at least"), so only `.py` files
  open in the editor. Not checked: the `microbit-fs` library itself. So the song goes in **`song.py`** as text
  in a string, and the player reads it line by line (not `import`, which would hold the whole text in memory).
- **Song format, first draft (12 Dec): `single/docs/song_format.md`.** Kuro: "yes, check python.microbit.org then
  draft the format". Lines starting with a keyword (`TECHNOBIT SONG 1`, `title`, `by`, `message`, `bpm`, `beat`,
  `rows`, `instrument`, `order`, `pattern`); `#` comments; rows = a row number + 4 cells, each a note (`E-5`,
  `C#5`) and an instrument (`01`, or `..` for the voice's last one); `...` carry on, `===` stop (as OpenMPT
  shows them); instruments as `instrument 01 lead square volume=64 duty=50` (settings as name=value, so more can
  be added); drums `kick snare hat`, played with `C-4`; effects left for later. Empty rows and trailing empty
  cells can be left out; ~2 KB for a full 64-row pattern. Example: bar 1 of test 6. Four open questions for
  Kuro at its end.
  - Kuro's answers: "1 - go with xm / 2 - numbers / 3 - as xm / 4 - full 64 tracker". So: `...` and `===` (as
    OpenMPT shows `.xm`), row numbers, volume 0-64, and every pattern 64 rows written out in full (read as: no
    `rows` setting and no leaving rows out; to correct if Kuro meant otherwise). The example is now the whole
    test 6 tune, generated from test 6's own cell lists (bar 1 matched the hand-written one); ~2.3 KB a pattern.
    Format version 1 agreed.
  - Kuro: "oh can xm do limited rows in a track? basically let's follow what xm does in most cases". XM patterns
    have 1-256 rows each, so: `pattern 00 rows=64`; timing by `bpm` + `speed` (a row = speed x 2.5 / bpm s;
    `speed 6` at `bpm 150` = 0.1 s, as the tests) instead of `beat`; a `restart` order position; notes C-0 to
    B-7. Kept: instruments 01-99 (XM allows 128), so the column stays 2 characters.
  - The cell: asked whether to take XM's full cell (note, instrument, volume, effect). Kuro: "we want effects and
    stuff so we'll need all that won't we? check our tracker website plans". Yes: phase 5 (effects) and phase 8
    (importing `.mod`/`.xm` with their effects) both need it. So every cell is `E-5 01 v48 A04`, dots when empty;
    the doc lists the planned effects with their XM codes (0 1 2 3 A B C D EC ED F). The player plays effects
    later. Cost: a 64-row pattern is ~4.4 KB (measured on the example), so ~3 different patterns beside the
    player in ~20 KB (my estimate before measuring was 3.8 KB).
  - Committed and pushed (Kuro: "commit and sync then carry on while I have dinner..."): `17a2b11`.
- **The player, version 1 (12 Dec): `single/player/main.py` + `song.py`.** Written while Kuro had dinner. Reads
  the text between the triple quotes line by line; each pattern becomes three bytearrays (note code 0 = `...`,
  1-96 = C-0..B-7, 97 = `===`; instrument; volume, 255 = none), ~1 KB a pattern. Works out which instrument
  plays which note by walking the order list, then draws each sound once (volume 64 = amplitude 31, so 4 voices
  never clip; `duty` for squares; drums drawn once per instrument with `random.seed(1)` so they're the same every
  time). Mixing as test 6, plus the volume column (`*=` on the frame). Effects are counted, not played. At the
  end of the order list it goes back to `restart`; B stops it.
  - Bug caught on the PC: `spare *= ...` inside the generator made `spare` a local variable (Python's rule, and
    MicroPython's), so it crashed; fixed with a local name `extra`.
  - Checked on the PC (pretend `audio`): the player's first time round is **identical to test 6** (100,000
    samples), given test 6 at the player's loudness (31, 31, 19, 27) and the same seed. A small test song: `v32`
    halves the swing (31 -> 15/16), a new note goes back to full, `===` silent, `duty=25` high 25% of the time,
    `restart 01` skips pattern 00 on the way round, 1 effect counted, 4- and 2-row patterns the right length.
  - On the board, first try: `ENOSPC` writing `song.py`: the player (16.5 KB, a third of it comments) and the song
    (5 KB) don't fit in the ~20 KB. Our flasher only strips comments when `main.py` alone doesn't fit. So for the
    run: a copy without comments (11.3 KB, blank lines kept so line numbers match), flashed, and `song.py`
    written over serial with the raw REPL (a small script of Claude's). It played: read + drew 15 sounds in
    1,062 ms, 7,872 bytes, 47,584 free; twice round the song (6,250 frames, exact); 17 frames over 2.5 ms, the
    worst 4.5 ms (test 6: 8.8 ms); longest wait 7.5 ms.
  - The board is left with that copy (round the song twice, then stops), so pressing reset plays it.
  - To decide with Kuro: how to fit the board (see `PLAN.md`).
  - Checked in python.microbit.org's source (`src/fs/fs.ts`, `project-actions.tsx`): no minify or
    comment-stripping step; the 20 KB limit (`commonFsSize`) is passed to the `microbit-fs` library, and a hex that
    can't be built shows `failed-to-build-hex` with the library's message (its exact text not checked). So in the
    editor, the explained player + a song won't flash either.
  - Kuro: "i thought we had a comment stripper pipeline?" We did, in `C:\bin\microbit_flash.py`, but it only
    stripped when `main.py` alone didn't fit, and only flashed `main.py`. Kuro said yes to extending it:
    `microbit_flash.py main.py song.py [folder]`: the first file as `main.py`, others under their own names
    (chunks numbered on across files); if they don't all fit, comments (then docstrings) come out of every `.py`
    file. VS Code's call (one file) is unchanged. Checked: one file gives the same hex byte for byte as before (300
    sizes and the player); two files read back exactly from the hex, for `main.py` sizes 100-399 too; on the board,
    the commented player + `song.py` in one command ("Too big with comments (21888 bytes of chunks, 20480 free),
    so flashing without them"), and it played twice round, as before. Copied to the breadboard project's
    `tools/windows/`, with a devlog entry and a README line there (not committed). The python.microbit.org side
    is still open (`PLAN.md`).
- **The editor copy (12 Dec).** Asked what to listen for, and option (a) for python.microbit.org; Kuro: "1 - what
  am i looking for 2 - yes". `single/tools/make_editor_copy.py` writes `single/player/editor/main.py` (the player
  without comments by Python's tokenizer, every line kept; its blank first line now says where it came from) and
  a copy of `song.py`; `--check` says whether it's up to date. Its own stripping code (not `C:\bin`'s), so the
  project stands alone. Checked: 409 lines in both; 11,411 + 4,905 bytes = 16,640 of 20,480 in chunks (81%); the
  flasher fitted them with no stripping; on the PC the copy plays exactly what the player plays (100,000 samples).
- **The player on the board, heard (12 Dec):** Kuro: "sounds good - commitpush both". Committed and pushed in
  both projects (Techno:bit and the breadboard's flasher copy).
- **Docs checked for what's next (12 Dec):** Kuro: "so erm what's next isn't clear in the plan - let's check all
  our docs are up to date and consistent". `PLAN.md`'s single-board part rewritten: a **Next** list at the top,
  in a suggested order (effects, more instruments, a real song to check the size, then the tracker page, because
  its preview copies the player); phases 1 and 2 folded into a short **Done** list (the details stay here); the
  stale bits fixed (the intro still described the phase table and "scaled down" mixing, the "corrections to the
  draft" section was history, the open "smaller player file" item is done by the flasher and the editor copy,
  and the tracker page said "64 rows" and "BPM" where the format now has 1-256 rows and `bpm` + `speed`).
  Also: `song_format.md` no longer says "nothing reads it yet"; `CLAUDE.md`'s layout lists `single/`'s files and
  "Where things stand" mentions the player and how to flash it; the top `README.md` and `single/README.md` say
  what's next.
- **Instruments come from the song (12 Dec):** Kuro: "effects yes but wait up - more instruments next? we want
  the song to be able to define its own instruments, just like tracker files". In format v1 an instrument only
  picks a sound built into the player (`square`, `kick`, `snare`, `hat`). `PLAN.md` step 2 reworded: the song
  describes each sound itself (a wave plus envelopes, one point per tick), the player has no sounds built in, and
  the presets become ready-made definitions the tracker page puts into a song. It means format version 2, to
  settle with Kuro first. Order kept: effects first.
- **Effects, part 1 (12 Dec):** Kuro: "commit and sync then start on effects". Committed `214d3ac`.
  - **Ticks first.** The player worked a whole row at a time; effects work on ticks (`speed` a row; a tick is
    2.5 / bpm seconds, as in `.xm`). Each tick owes 78,125 quarter-samples and a frame pays `bpm` x 128, so the
    frames per row come out the same as before. Patterns now keep each cell's effect (character 0-F + 1) and
    amount (the two hex digits). Checked on the PC: with no effects it plays exactly what the old player played
    (the example song twice round, 200,000 samples; the small test song).
  - **The effects that act at one moment, as FastTracker 2 / OpenMPT play them:** `Cxx` set volume (hex: `C40` =
    64); `Bxx` jump after this row; `Dxx` pattern break (read as a plain number, as `.xm` does: `D10` = row 10);
    `Fxx` speed under 20 hex, bpm from 20 hex (`F00` ignored), acting on this row; `ECx` cut (volume to 0) at
    tick x; `EDx` the whole cell starts at tick x (x of a row's ticks or more: never plays). A cell's work (note,
    instrument, volume) can now happen on any tick, for `ED`. A `B` jumping back counts as going round the song
    (so `LOOPS` stops a song that loops by `B`).
  - Checked on the PC with one small song per effect, each row at its own volume so the frames show which row
    is playing: all as expected (e.g. `EC3` = 12 loud frames then 12 silent; `F03` rows = 12 frames; `D02` then
    `B00` play rows 0, 1, 2, 3 of the next pattern... round twice).
  - **On the board:** an effects demo (the example song, one pattern: rows 0-31 with `EC2` stabs, `ED3` snares,
    every other lead note `C20`; `F04` from row 32; `F06` on row 0). Three full patterns (13.5 KB) didn't fit
    beside the player. Read + drew in 1.1 s, 46 KB free, 5,208 frames exact; 14 frames over 2.5 ms (worst ~4.5
    ms), longest wait 7.8 ms: the same as the old player (17, 4.5 ms, 7.5 ms). Looking at every cell every tick
    costs almost nothing. Serial was silent after the first flash again; listening from before the flash worked.
  - Docs: the format's effects table has a "Played yet?" column; `single/README.md`; the player's own comments.
    The editor copy regenerated: 13.5 KB (was 11.4), 91% of the 20 KB with the song; it plays the same as the
    explained player.
  - Kuro on the demo: "sounds good".
- **Effects, part 2 (12 Dec): volume slide and arpeggio, on the PC.**
  - `Axy`: x up or y down on every tick but the row's first, within 0-64; `A00` repeats the voice's last slide
    (as FastTracker 2). Checked: `v64` + `A08` goes 31, 28, 24, 20, 16, 12 (loudness) a tick at a time; `A00`
    carries on to 0; `A40` slides up from `v00`; `A0F` stops at 0.
  - `0xy`: ticks 0, 1, 2, 0, 1, 2...: the note, x up, y up; the row after, back to the voice's own note.
    `draw_sounds` also draws the chord's other notes (it now tracks each voice's note as it walks the song). A
    switch picks up the new loop at the song clock, like any note. Checked tick by tick: `047` on A4 = A, C#5,
    E5 round and round; `037` on C5 = C, D#, G; `000` stays put; the next row is back on the note.
  - The old songs and the effects demo play exactly as before; the editor copy plays the same as the player.
  - **The player no longer fits:** without comments 15.5 KB (11.4 before effects); with the example song 20,736
    of the board's 20,480 bytes (101%). Measured: 5 KB of the 15.5 is indentation (the tick loop's code is 5-7
    levels deep); 1 space a level would save 3.7 KB; squeezing the song's lining-up spaces only 0.3 KB. Asked
    Kuro which way to go. Not tried on a board yet for that reason.
- **Tabs (12 Dec).** Kuro: "tabs yes but... damn so little memory. Maybe we 'compile' our text file song into
  someting more compact?"
  - A `with_tabs()` in both `single/tools/make_editor_copy.py` and `C:\bin\microbit_flash.py`: each line's level
    comes from Python's tokenizer (so 2-space files work too), one tab a level; lines inside a multi-line string
    are left alone; every line stays where it was; the result must parse to the same program (the tool asserts
    it; the flasher keeps the spaces if not). The flasher now strips comments *and* tabs on the first fallback,
    then docstrings. Fixed on the way: a `pass` standing in for a docstring got space indents (would clash with
    tabs); it now takes the docstring's own indent (saved before the line is blanked: the first try read it
    after, and a test caught it).
  - Checked: the editor copy is 11.7 KB (was 15.5), 83% with the song, the same program (AST), and plays the
    same on the PC. The flasher: a file that fits gives the same hex as before; the player goes on tabbed and
    is the same program; a made-up 40 KB 2-space file needing docstrings out too still runs (every function,
    every line in place, a string's spaces kept). Copied to the breadboard project's `tools/windows/`, with a
    devlog entry and its README's "squeezing" table updated (its plan had 1-space indents as the next squeeze).
  - **On the board:** effects demo 2 (demo 1 plus `A04` on the lead and `0C0` octave bass in the fast half).
    MicroPython runs the tabbed code. Read + drew 17 sounds in 1.2 s, 45 KB free, 5,208 frames exact; worst
    frame 5.0 ms (14 over 2.5 ms, as before); longest wait 7.8 ms (as before) but 175 waits over 6.5 ms (38 with
    demo 1): the arpeggio's per-tick work sits between frames. To watch.
  - Kuro on demo 2 (asked "demo?": it had played once while Claude read the timings; restarted over serial):
    "yeah sound good". Volume slide and arpeggio pass on the board.
  - **Compiling the song, measured** on the example (one 64-row pattern, 256 cells, 170 with something in them;
    ~8 KB of the board's files are left beside the player): the text is 4.9 KB a pattern (~1.7 patterns fit);
    text with only the cells that have something ~1.3 KB a pattern (~6 fit); packed bytes as `.xm` packs them
    (1 byte for an empty cell, a flags byte + only the parts that are there) ~0.46 KB a pattern (~17 fit). For
    Kuro to choose.
- **Songs compiled for the board (12 Dec).** Kuro: "yep" to packed bytes before the pitch slides.
  - `single/tools/compile_song.py`: reads and checks `song.py` (the text reader moved here from the player), and
    writes `song.bin`: `TBSONG`, a version byte, bpm/speed/restart, the order list, title/by/message as
    length-prefixed text, each instrument as its number + its text (so format v2's instruments can change
    without changing this), then each pattern: number, rows-1, and every cell as a flags byte (1 note, 2
    instrument, 4 volume, 8 effect) + only those parts, the same numbers the player keeps in its bytearrays.
    Layout written up in `song_format.md` ("The compiled song"). Errors name the line: checked with 9 broken
    songs (a wrong note, an undefined instrument, v99, a bad effect, a missing part, rows out of order, an
    unknown sound, an order list with a missing pattern, a typo in a word).
  - The player reads `song.bin` (its text reader, `note_code` and the note names gone): 22.0 KB explained (was
    22.6), 11.0 KB on the board. Example song: 4,991 bytes of text -> 652 compiled; the three-pattern demo
    13,482 -> 1,823.
  - Checked on the PC: all 13 saved runs from the text-reading player are identical sample for sample (the
    example, the small song, both demos, the 7 effect tests, the arpeggio test); the editor copy too.
  - `make_editor_copy.py` compiles the song itself into `player/editor/song.bin`; `--check` also says if
    `player/song.bin` is out of date; no `__pycache__` from importing the compiler. `player/editor/song.py`
    moved to `_to_delete/` (Claude's `git mv` had staged it, with the `_to_delete/` copy: unstaged again).
    Player + example song: 58% of the board's 20 KB.
  - **On the board:** effects demo 3, three patterns (00 plain; 01 stabs/late snares/quieter lead; 02 fast with
    octave bass, fading lead and `D00` at row 31), order 00 01 02 01: didn't fit as text, 1.8 KB compiled. Read
    + drew 17 sounds in 1.06 s (text: 1.25 s), 43 KB free, 5,208 frames exact; worst frame 4.7 ms (16 over 2.5
    ms); longest wait 9.5 ms (as test 6's 9.6-9.8), 159 waits over 6.5 ms. To watch.
  - Not tried yet: adding `song.bin` in python.microbit.org (its source says non-`.py` files are added and
    flashed, just not opened).
- **Plan tidied (12 Dec):** Kuro: "oh come on - plan - 1 is all done". The finished effects and fitting work moved
  from "Next" to "Done"; pitch slides are now Next item 1. From now on finished steps go to "Done" straight away.
- **Instruments in the song: format version 2 (12 Dec).** Kuro: "and we still don't have instruments in our sog
  format? park pitch slides, sort out instruments and test song...". Pitch slides parked (under "After that").
  Claude's draft followed FamiTracker / the Game Boy; Kuro's answers: "1 - keep simple and our pages tracker will
  work with it" (envelopes one number a tick, not `.xm`'s points-and-times), "2 - semitones it is" (pitch only in
  whole semitones: finer pitch is the pitch-slide problem), "3 - sounds cool" (drawn waves of up to 32 numbers 0-15,
  as the Game Boy's wave channel), "4 - as recommended" (`===` stops at once; a release part could come later).
  - **Format:** `instrument NN name`, then `wave square [duty] | triangle | saw | noise | 2-32 numbers 0-15`, and
    optional `volume` (0-64), `pitch` (-48..48 semitones), `duty` (1-99, squares only) envelopes, one number a
    tick, the last holding, `|` marking a loop. Noise on C-4 and up is plain hiss; each octave lower holds each
    random sample twice as long. Effective volume = the voice's volume (column, C, A) x the volume envelope.
    `TECHNOBIT SONG 2`; the compiler turns a version 1 song away with a message. The example song's drums became
    instruments: kick = square, `volume 56 48 40 32 24 16 8 0`, `pitch -6 ... -30` (the old 180 -> 45 Hz fall,
    played on C-4); snare = noise `volume 56 39 25 14 6 2 0`; hat = noise `volume 56 19 2 0`.
  - **Compiler:** reads the instrument lines (an instrument's lines end at the first other line), checks them
    (10 broken songs: no wave, an unknown wave, a point of 16, volume 70, pitch -60, duty on noise, two loops, a
    loop at the end, a wave line with no instrument, an old v1 instrument line), packs them as numbers (wave,
    duty/points, 3 envelopes as count/loop/values, pitch + 64). The example: 587 bytes compiled.
  - **Player:** no sounds built in, no one-shots: `draw_wave` (square/triangle/saw/drawn as exact loops),
    `draw_noise` (1,024-sample loop), every loop an instrument can need drawn up front (each note x pitch steps x
    arpeggio steps x duties), keyed by instrument, note and duty. Each tick a voice works out its envelopes at its
    age (ticks since its note started) and picks its loop; the arpeggio's own switching code went (the general
    pick replaces it).
  - **Checked on the PC:** squares at full volume play exactly as before (the 7 effect tests, the arpeggio test,
    the small song with a 25% square: all identical to the saved runs). New features measured tick by tick:
    triangle/saw/drawn shapes, a looping volume envelope (31, 15, 7, 23, 7, 23...), a looping pitch envelope (A4,
    A5, A4...), a duty envelope (52%, 26%, 12% high), a held pitch step, noise on C-5 (hiss) and C-2 (held 4).
    The editor copy plays the same; 61% of the board's 20 KB.
  - **On the board:** the example song (22 sounds drawn in 0.9 s, 44 KB free, 6,250 frames in exact real time).
    Waits over 6.5 ms rose to 572: so a voice now only picks its loop again when it can have changed (a new note,
    a row's first tick, a pitch or duty envelope, an arpeggio): 460. A measuring copy timed each tick's work: 0.9
    ms on average of a 16.7 ms tick, at most 4 ms, 98 of 1,536 ticks over 1.5 ms. The "waits over 6.5 ms" count
    turns out not to mean lateness (the speaker asks unevenly; test 2 showed a regular 7 ms gap doing almost
    nothing): the song keeps exact time.
  - **Listening test 6** (`listen6.html` in the scratchpad): old and new drums, alone and in the song. Kuro:
    "i can't really tell the difference". Drums as instruments pass.
- **The test song: Korobeiniki from the band (12 Dec).** Kuro: "just take the first four tracks from kourbeki".
  - `single/tools/band_to_song.py`: a band `.xm`'s tracks 1-4 -> `single/songs/<name>.py`, keeping the band's
    instrument numbers so cells copy across; `===` on row 0 of any empty voice (the band stops all sound at each
    pattern's end); `bpm 150`, `speed 12` (a 200 ms row, 12 ticks of 17 ms). The band's MakeCode sounds (wave,
    start/end pitch, start/end volume, length) became instruments: tone = square; kick = triangle (nearest to
    MakeCode's sine) pitch +12 -> -7 over 6 ticks; snare, clap (volume fluttering for the tremolo), hat, open hat,
    crash = noise with fades of 10, 7, 4, 16 and 49 ticks; tom = triangle +8 -> -1; pew = square +30 -> +5;
    Hoover = saw +9 -> 0, 13 ticks (MakeCode's vibrato left out). The two-pitch sounds share one instrument: the
    high one is the low one moved up by exactly the gap between their notes.
  - Korobeiniki: 16 patterns, a 64-step order list, ~7 minutes; 36,574 bytes of text, 5,311 compiled.
  - **On the board, try 1:** read only 3 patterns, then `KeyError`. **A flasher bug:** since it took several
    files (12 Dec), it turned `\r` into `\n` in every file, binary ones too, so each byte 13 in `song.bin` (here
    pattern 13 in the order list) became 10. The earlier compiled songs had no 13s. Fixed: only `.py` files get
    their line endings tidied. Checked: a file of every byte value 0-255 reads back exactly from the hex; a `.py`
    with Windows line endings still loses its `\r`s; a program on its own gives the same hex as before. Copied
    to the breadboard project, with a devlog entry.
  - **Try 2:** all 16 patterns read, then `MemoryError` drawing the sounds (80 sounds, 21.3 KB of samples, plus
    10 KB of pattern lists and MicroPython's overhead per object).
  - **Smaller sounds:** `find_loop` now judges a loop by how far out of tune it would play (its distance from a
    whole number of cycles shared over the cycles it holds), with `GOOD_ENOUGH = 0.001` (0.1%): worst 1.7 cents
    over every note C-2 to B-7, the same as before (1.6), but the shortest loop that's good enough is shorter:
    notes 16.0 -> 12.2 KB. Measured first: the old rule loosened to 0.01 saved as much but cost up to 15 cents.
    All noise instruments share one noise loop per hold (each keeps its own envelope): 5.3 -> 1 KB. And a
    `gc.collect()` between reading the song and drawing. Sounds: 21.3 -> 13.3 KB. PC checks unchanged (effect
    timing and loudness, arpeggio notes, every instrument feature).
  - **Try 3:** it plays. Kuro: "it's playing music". (Kuro then unplugged the board to stop it, so the end-of-song
    report wasn't read.)
- **Committed and pushed** (Kuro: "commit and sync both"): Techno:bit `2b09dfd`, breadboard `83e580d`.
- **The tracker page, first version (12 Dec).** Kuro: "so we are finally ready for a pages io tracker?". My first
  list was mostly checks; Kuro: "look i just need a tracker as... didn't i describe this earlier? trakcs,
  instrumwnts, sets of instruments, fx, etc?". Yes (11 Dec: presets, help, imports), and the plan's step had lost
  the instruments part when it was rewritten: put back. "bascically we're making pro/fasttracker in our webpage,
  using our own fomat and the like yeah?": yes, with 4 tracks, instruments made from waves, our effects and our
  file format. "can you just get to mvp please".
  - **`tracker/`**, plain HTML and JavaScript, no libraries, no build step: open `index.html` from disk. No ES
    modules (they don't load from `file://`): each script makes one global (`Song`, `Player`, `SETS`).
  - **`song.js`** is `compile_song.py` in JavaScript (read and check, pack), plus a writer that lays a song out as
    `song.py`. **`player.js`** is the player's `draw_sounds` and `play` in JavaScript, at 7,812.5 samples a second,
    mixing as the pretend `AudioFrame` does (each step cut to 0-255). Noise uses mulberry32, seeded 1, instead of
    MicroPython's random numbers.
  - **Checked exactly:** all 20 v2 songs we have (the example, Korobeiniki, the effect and instrument tests):
    `song.js` packs the same bytes as `compile_song.py`, and the text it writes compiles to them again; `player.js`
    makes every sample the same as the player run on the PC (noise swapped for triangle in both), 3.2 million for
    Korobeiniki. Made permanent as `single/tools/check_tracker.py`, with a test song of its own that uses every
    effect and wave (the scratch tests would be lost): 3 songs, 4 seconds. Checked it fails when it should: a note
    cut moved one tick late in `player.js` -> "sound DIFFERENT" for the test song only.
  - **The page:** the grid (notes by key position, `e.code`, so any keyboard layout works; `1` or `` ` `` = `===`;
    digits and hex typed into the other columns; Insert/Backspace push and pull a track's rows; Ctrl+C/V a track;
    undo/redo of every change; mute), the order list, the instrument editor (wave, duty, a drawn wave drawn with
    the mouse, envelopes typed in the song format with bar pictures; a bad envelope turns red), the sets, the
    status line explaining whatever's under the cursor, the effects table, play (song, pattern looped, from the
    cursor; the playing row is followed), save `song.py` / `song.bin` / the player, open a `song.py`, and the
    song kept in the browser between visits (`localStorage`).
  - **Playing:** the page renders the whole song with `player.js`, then plays it as one sound. Each sample is held
    twice at 15,625 a second (not every browser takes a sound at 7,812.5). Korobeiniki (7 minutes) takes 0.23 s.
    Changes show next time you press play.
  - **The meter:** the compiled size; the board's file space (the player's board copy + `song.bin`, counted in
    128-byte chunks as `make_editor_copy.py` does: Korobeiniki 85%); and the memory for sounds + patterns
    (patterns at 20 bytes a row): up to 24 KB "fits" (Korobeiniki 23.0 KB plays), to 31 KB "might not fit: try it
    on a board", over that "too big" (try 2 ran out at about 31 KB).
  - **The sets** (`sets.js`), written in the song format and read with its checks: "Drum kit: basic" (12: kick,
    boom kick, snare, fat snare, hat, open hat, clap, crash, tom, rim, cowbell, shaker), "Drum kit: the band" (the
    10 from `band_to_song.py`), "Melody" (13: lead, thin lead, buzz, piano, trumpet, guitar, organ, flute, bell,
    strings, reed, major and minor chord), "Bass" (6), "Game sounds" (7). The organ, bell, reed and sine-bass
    waves are drawn: a few sine harmonics added up and scaled to 0-15. Not listened to by Kuro yet.
  - **`make_editor_copy.py`** now also writes `tracker/board_player.js` (the board copy as a JavaScript string,
    for **Save player** and the meter), and `--check` checks it too.
  - **Tested headless** (Chrome `--headless=new`, driven over its debugging port by a Node script; nothing on
    Kuro's screen): typing notes, `===`, volume and effect; undo/redo; adding a set; opening and playing
    Korobeiniki (the cursor follows; the audio runs); a bad envelope shown red; no errors in the page. Screenshots
    found two things, fixed: boxes meant to be hidden showed (the style sheet's `display: block` beat `hidden`),
    and the order list wrapped.
- **Sample tunes for testing (12 Dec).** Kuro: "i need some sample tunes to test - i'm not writing it! i'll just
  test some simple notes to check the editing works". `band_to_song.py` turned the band's other five tunes into
  songs: Canon, Ode to Joy, Midnight Diner, Manic Miner, Major General, now all six in `single/songs/` with their
  `.bin`. Manic Miner needed the band's instrument 11, its tape-loading noise (MakeCode: noise at 1,000 / 1,600 /
  2,000 Hz with a warble, full volume, 1 s, played on C-4 / G-4 / C-5). Our noise is plain hiss on C-4 and up, so
  the three would sound the same: the instrument (`tape`: noise, volume 40, pitch -24) plays them two octaves
  down, where each holds its samples 4, 3 or 2 times: rough, rougher, roughest. It's only added to songs whose
  tracks 1-4 use it, so Korobeiniki converts byte for byte as before. All six fit, by the tracker's meter: files
  75-85%, memory 18-23 KB. `check_tracker.py` (now 8 songs): all the same bytes and samples. Not yet played on
  a board, apart from Korobeiniki.
- **Examples on the page (12 Dec).** Kuro: "the webpage needs the exmaple songs on it somehwere ... we do need
  samples song sinstruments fx etc for our page".
  - An **Examples** menu at the top of the tracker. A page opened from disk can't read other files, so
    `make_editor_copy.py` now also writes `tracker/examples.js`: every song in `single/songs/` as text (each
    checked by `compile_song.py`), the demo first; `--check` covers it. 269 KB. Opening one is undoable.
  - **A demo song, `single/songs/frere_jacques.py`:** *Frère Jacques* (traditional) arranged by us as a 2-part
    round, 6 patterns, bpm 120, ~50 s. Instruments copied from the sets: piano, flute, trumpet, lead, pluck bass,
    kick, snare, hat, open hat, clap, crash, organ. Effects: `0` (chords played as arpeggios in the intro, then
    quietly behind the tune), `C` (`C10`: those chords at 16), `A` (the last note fades, `A02`), `EC` (the open
    hat cut), `ED` (a flam at the end of a snare fill), `F` (it slows down at the end, `F07`, `F09`; `F06` puts the
    speed back on patterns 00 and 01, since the song restarts at 01: first written without the one on 01, found by
    timing pattern 02 the second time round). 3,248 bytes compiled, memory 22.1 KB (fits). Made by a one-off script
    (not kept: the song is the master copy).
  - Tested headless: each of the 7 examples opens from the menu and plays; no errors.
  - Kuro: "the demo?", "oik launch iyt": a link can now open an example (`index.html?example=0`, undoable);
    opened in Kuro's default browser (Chrome) with the demo loaded. (Sound can't start by itself: ▶ Song.)
- **64-row examples (12 Dec).** Kuro: "ok but these are all 32 row - let's keep tetris and canon with 32 - but
  let's make some proper 64 row old school tracks as examples".
  - Three new tunes of our own (the plan allows new tunes made with AI: no copyright question), 4 channels, 64
    rows, each in a different old-school style and showing different instruments and effects:
    - **Neon Grid** (A minor, bpm 125): Amiga demoscene. Drums on one channel (kick, hat, snare, hat...), octave
      bass, chords as arpeggios (`037`, `038`... close together in octave 4), a saw lead with fades (`A02`), snare
      fills, a breakdown fading in on the volume column and cut short after 32 rows by `D00`. 65 s, 19.6 KB.
    - **Pixel Quest** (C major, bpm 150): 8-bit game music. A pulse lead (square 25 with a duty envelope), chord
      stabs cut short (`EC2`), a root-fifth-octave bass, a triangle kick, a "coin" in the intro, an arpeggio
      flourish (`038`) on a long note. 45 s, 16.1 KB.
    - **Starfield** (D minor, bpm 112): slow synthwave. Saw strings (slow attack) as arpeggios, a saw bass in
      eighths with accents on the volume column (`v64`/`v36`), a square lead that scoops up into each note, a flam
      (`ED3`), a breakdown with the tune an octave down at half volume (`C20`). 69 s, 16.4 KB.
    Written with a small one-off composing script (not kept: the songs are the master copies). None clips.
  - Ode to Joy, Midnight Diner, Manic Miner and Major General left the examples: moved to `_to_delete/`
    (`band_to_song.py` remakes them).
  - Kuro also asked: "oh so jesus on es... that's just an amiga demo... can we have that music as an exmaple?".
    No: *Jesus on E's* (LSD, 1992) is under copyright, and sampled other records. A style can't be copyrighted,
    so an original tune in that early-90s rave style can be added if Kuro wants.
  - `check_tracker.py` (8 songs) all the same; every example opens and plays in the page.
- **The grid follows the music (12 Dec).** Kuro: "64 rows is longer than brower can shwo - it needs to autoscroll as
  it plays". While playing, the grid scrolls to keep the playing row in the middle. Checked headless: Neon Grid's
  rows 19, 40, 61, then the next pattern's row 18, each on screen.
- **Committed and pushed** (Kuro: "commit and sync"): `1d28462`. Kuro: "ok so that rocks - tracker works".
- **Starfield on the board (12 Dec).** Kuro: "lets get starfield onto the microbit and see how it sounds". The board
  copy of the player with `songs/starfield.bin` as `song.bin`, flashed with `microbit_flash.py`. The board's report
  (read after a Ctrl-C, Ctrl-D restart: the first one went by while the port came back after flashing): 50 sounds
  drawn in 2.3 s, 23,296 bytes used by the song and its sounds, 31,376 free. Plays.
- **Too quiet (12 Dec).** Kuro: "it's... quiet - it's a tinyh speaker - i think our tuned need to be loud".
  - Why: each voice swings at most 31 of 127 (`LOUDEST`), so four voices at full volume just fit; most of the time
    the mix uses well under half the range. And Starfield is soft: its rms 28 against the old Korobeiniki's 44.
  - Tried `set_volume(255)` (the speaker's volume): Kuro: "it is barely audible": no help. (Called the instant the
    board started, after a Ctrl-D restart, it locked the board up, not even Ctrl-C answered; called just before
    `audio.play` it's fine. A tiny test program showed `set_volume` itself works.)
  - Checked on the board: adding frames (`+=`) and scaling (`*= 2.0`) stop at 0 and 255, never wrap round, as
    our PC copy assumes. So bigger voices are safe: the loudest peaks just get flattened.
  - Measured with the page's player, `LOUDEST` 31 / 47 / 63 / 80 / 100: at 63 every song is about twice as loud
    (rms 23-45 -> 45-82), with 1-3% of samples clipped for the new tunes and ~12% for the band's square-heavy ones.
  - Starfield with `LOUDEST = 63` (and the volume call) flashed for Kuro to hear. Kuro: "it's playig but;... still
    quioet".
  - **A loudness test on the board:** four sounds in turn, a number on the LEDs: (1) our samples at the largest
    swing (0/255), (2) at swing 31, (3) `music.pitch(440)`, (4) `Sound.HELLO`. Kuro: "all sound about the same
    volume". So the speaker is already as loud as it gets at our swing of 31: bigger samples don't come out
    louder. **Decided: the player stays as it is** (`LOUDEST = 31`, no `set_volume`; the louder copies were only
    test copies). Loudness on this speaker comes from brightness (square waves, octaves 4-6, bright bass), and
    for real volume, hardware: the sound also goes out on pin 0 (a powered speaker or an amplifier board).
- **The 64-row Korobeiniki on the board (12 Dec):** the real player (board copy) with `songs/korobeiniki.bin`,
  to hear our loudest. Kuro: "well it sounds quiet but - it works".
- **LED strip: the board test (17 Dec).** Kuro's strip: M5Stack Digital RGB LED Weatherproof Strip SK6812 (30
  LEDs, a 3-pin plug at each end: red, white, green). Wiring found by trial: red -> 3V, white -> GND, green (data)
  -> **pin 1**; data goes in at the **female** plug's end (the first time it lit all 30 white: the green was on
  pin 0, which carries the sound, so the strip got the sound wave as data). `neopixel` on pin 1: one update of 10
  LEDs ~0.9 ms (a frame lasts 4 ms). Canon silent, the strip updated every 30 ms from the voices: OLED alone 57.8 s,
  OLED + strip 57.9 s, strip alone 57.7 s (expected 57.6), 0.3 KB more memory. Listening test (1 = OLED, 2 = OLED +
  strip, 20 s each, 1-2-1-2): Kuro: "no difference" (late 31/40 ms vs 140/130 ms). **Colours:** on the micro:bit's
  3V only the red part lights (R, G, B, W test: Kuro "everything is red"): SK6812s are 5V parts, green and blue
  need more voltage. Full colour needs the strip powered from ~4.5V (a 3xAA box, its minus also to the micro:bit's
  GND); Kuro can't do that now ("what can we do with just the board via usb power?"): so the effects are built and
  checked in full colour in the tracker's preview, and on his strip they show in red for now.
  Kuro then: "remember we did manage to get white initially even if it was pin 0": so a full-brightness test (3
  LEDs, R/G/B/W at 255): "all still red". So not the brightness: SK6812s want about 3.5 V or more, and at 3 V only
  red (the lowest voltage) lights. The effects on the board (page's files, OLED tracker view + strip, Canon silent):
  meter 57.8 s, rainbow 57.8 s, tracks 57.9 s (expected 57.6): all move right, in red.
- **LED strip: a WS2812B works on 3V (17 Dec).** Kuro: "this is the led strip that works fine for the breadboard
  project with all the colours". His other strip, a WS2812B (pieces of 8): at 255 on 3 LEDs, R red, G green, B
  blank; at **brightness 32** on 8 LEDs it cycles red, green, blue and white: Kuro "cycling all red/green/blue/white
  (bit stuttery first loop now working great now)". So `strip.py` keeps every colour at most 32 of 255 (`BRIGHT`):
  at 3V the voltage drops when they're bright and blue goes first. The M5Stack SK6812 stays red-only at 3V.
  The effects on the WS2812B (Korobeiniki, the board's copies): Kuro: "yes that looks like a note rainbow", "meter
  works", "track lights look good". He noticed the meter lit 6 green of his 8 LEDs (it was made for 10), so the
  number of lights is now a setting (`LEDS`, set by the tracker; the meter's colours by tenths of it).
- **LED strip: one extra at a time (17 Dec).** With the OLED (bars) and the strip (track lights) together, Kuro:
  "track lights later on while playing started stuttering"; "lights look in time but sound stutters, maybe even
  slows down slightly"; "more than a minute - could have been 2nd play maybe even 3rd". Likely memory running low
  (longer clean-ups), not measured: Kuro: "we're really running lwo on time - we'll have to come back and look at
  the stuttering". So for now the tracker takes **one extra at a time** (Kuro asked "should we go either/or for
  now?"): picking the strip turns the OLED off, and the other way round. The stutter is in PLAN.md.
- **LED strip: the tracker and the check (17 Dec).** The page: an "LED strip" setting (off, level meter, note
  rainbow, track lights) and the number of lights (1-10, 8 to start), kept in the browser; a pretend strip that
  lights as the song plays (`tracker/strip.js`, a copy of strip.py's colours; shown brighter than the board's);
  Send, Download .hex and Save player add `strip.py` (the effect picked, shortened: 1.1-1.2 KB, its `LEDS` line
  set); the meter counts its files and memory (measured with the OLED: meter ~1.8 KB, tracks ~3.2 KB; the rainbow
  a guess, 2.5). `player.js` now also gives each voice's instrument (`insts`), as main.py's `voice_inst`.
  `tools/check_strip.py`: for every song, the page's instruments match main.py's, strip.js's colours match
  strip.py's (each effect, 10 and 8 lights), and the board's copies light as the full strip.py. It found a slip:
  the full strip.py ran the meter and the track lights whatever `EFFECT` said (now each checks it, as oled.py
  does). Two deliberate breaks in strip.js were caught. Headless page test (muted): each effect lights, the hex
  holds main.py, song.bin and strip.py, picking the OLED turns the strip off, no errors. Seen there: on Neon Grid
  the rainbow stays red: track 1 is the drums, all on C, and the rainbow follows the first track playing a note.
- **LED strip: Kuro's page test (17 Dec).** Deck the Halls with the level meter and the track lights: fine. "rainbow
  is a blick flickery - fixing that needs to go in the plan, as does fixing the other led strip as it's still just
  red even at the lover levels - and i struggle to see how lighting 1 green led is too much power when lighting
  loads of red ones is fine". He's right that it isn't power (how much current), and the voltage idea doesn't fit
  either: the same strip lit all 30 white the first time (rubbish data on pin 0). Next idea: it's an RGBW strip
  (4 bytes a light). Both in PLAN.md. Tried at once: the M5Stack strip with `bpp=4`, R/G/B/W at 32 on 8 lights:
  Kuro: "all red still". Not RGBW, then; its spec (Kuro's screenshot) agrees: "RGB LED Strip", LED
  xdx-5050RGB-60-60, IC SK6812, "Operating voltage: 5V". Next, a 4.5V supply: Kuro: "well i only have 2xaaa
  micreobit battery packs so we're stuck for now - update docs inc plan and we'll have to come back to this".
  A USB-to-croc-clip lead ordered (Kuro: "ordered a single amazon usb to croc clips").
- **LED strip: the M5Stack strip shows colours after all (18 Dec).** Kuro: "when I turned the old strip on again
  today before switchg it - I'm seeing colours! RGB moving along the strip slowly" (the 4-byte test still on the
  board, so the colours landed out of place), "Then I did try a different strip, and that does the same. So I got
  away with hooking it up incorrectly yesteday". The ordinary R/G/B/W test at 32: lights 1-8 right in every colour
  (lights 9-10 stayed green and red: the test sends only 8, so they keep old colours). Nothing changed but the
  clipping: most likely a poor clip contact on 17 Dec (red needs the least voltage). The voltage reasoning (5V
  part) was wrong for this strip at our dim level. README corrected; the 5V lead is a fallback.
  Kit: Kuro also ordered 5 packs of 2 USB-A-to-crocodile-clip leads (The Pi Hut, £2.70 a pack): "it'll all be
  useful at some point". So 11 USB 5V leads in the kit, for strips that do need 5V (longer or brighter ones).
- **LED strip: a clean start (18 Dec).** Kuro: "only first 8 LEDs get used, so others just stay in previous state
  ... when starting the tune we should clear all the LEDs first so we always get a clean start". Why: strip.py
  only sends a light when it changes, and every light starts as "dark", so at the start nothing was sent at all.
  Now `Strip()` first makes `BLANK = 60` lights dark (about 2 ms, before the sound starts), then uses `LEDS`.
  Board copies ~70 bytes bigger (meter 1,311, rainbow 1,171, tracks 1,234). Board test: a silent program lit all
  30 white (Kuro: "nice to know 3v from the microbit can do that"), then Korobeiniki with track lights on 8:
  "white cleared, only first 4 lit - works". On the way the board showed **504** and ignored reset: a 5xx code is
  the micro:bit's own "copying a program over USB failed" (504: timed out), not our program; flashing again
  cleared it, and Korobeiniki then played a few minutes with no error. (Claude was reading the USB serial port
  while it happened: don't poke the port during a test.) Later found: a USB listener Claude had started was still
  running (unseen) through the reboot and the next flashes: most likely the cause of the 504.
- **LED strip: all the lights, up to 30 (18 Dec).** Kuro: "given we can light all 30 from the 3v mcrobit... Let's
  just all available LEDs. Easiest is the note rainbow: just keep the river flowing down all available LEDs. Level
  meter will need to scale to hw many LEDs are available ... Tracks... I guess split into 4 sections? ... fun
  integer maths when you've got a number like 30". The rainbow and the meter already went by `LEDS` (the meter's
  split by tenths: 30 = 18 green, 6 yellow, 6 red); the track lights now split the strip in 4: light i for track
  `i * 4 // LEDS` (8 lights: 2 each; 30: 8, 7, 8, 7). Up to 30 in the tracker (the pretend strip wraps).
  `check_strip.py` now checks 30, 10, 8 and 3 lights: same. Board (Canon, speaker off, once round, 30 lights;
  57.6 s expected): tracks 57.7 s, rainbow 57.7 s, meter 57.5 s; free memory 23-24.5 KB.
  Then Kuro: "the device should autodetect how many leds are available". It can't: a strip only listens (colours
  go in, nothing comes back), so the board can't tell 8 lights from 30 or none. Kuro: "tracker sets it is fine -
  option 2": the Lights setting stays, starting at 30 (strip.py's own `LEDS = 30` too). And "let's tidy up the
  input boxes": the Lights box showed 400 while using 30; now it shows the number used. All 7 number boxes
  checked headless with 400, -4, abc and 7.6: each shows what it uses.
- **The Beat maker, built (19 Dec).** Kuro: "start the beat maker". `tracker/beats.js` (loaded before tracker.js,
  which calls it in a few places: renderAll, the playing row, Stop, setUp). A switch at the top, Tracker | Beat
  maker (body's data-mode); kept in the browser; `?mode=beats` / `?mode=tracker`; a first visit opens the Beat
  maker, with a new example, `single/songs/first_beats.py` (made with the Beat maker's own code in headless
  Chrome: 2 patterns, C pentatonic, melody, bass, harmony, drums). The grid only reads and writes the real
  pattern: a track becomes 16 beats (each beat row 0, 4, 8...; one note a beat; === on an empty beat after a
  note, also wrapping round from the last beat, so a note lasts a beat, as in MakeCode; drums get none). A
  track it can't show (notes between beats, volumes or effects, notes off the scale, two instruments, drums it
  doesn't have, a pattern that isn't 4-64 rows in whole beats) is greyed out with why, and never changed.
  Instruments: a track's notes keep the instrument it uses most; otherwise the ready-made sound by name (lead,
  bass, piano for Harmony, the basic kit's drums), added to the song the first time it's needed. A new scale
  moves every note to the same row of the new scale (the same tune in minor, say), one undo. On opening a
  pattern whose notes don't fit the scale picked, it picks one they fit. Tabs in the tracks' order (Melody,
  Bass, Harmony, Drums: track 1, 2, 3, 4), so the Tracker's columns match. Colours: MakeCode's row colours
  (#b4009e at the bottom ... #a80000 at the top), the other tune tracks as dots in their tab's colour (none on
  Drums), a gap between bars, the playing column lit. On a phone it's the Pattern tab (the tabs stay: the Song
  tab has Send). "Show me" switches to the Tracker. Help and tracker/README have a Beat maker section.
  Tests: "beat maker" in page_tests.js (a first visit, notes, ===, a second note on a beat, undo, bass an octave
  down, dots, drums added and one a beat, a new scale, a locked track left alone, + 16 more beats, the playing
  column, the switch kept, ?mode=beats) and the phone test (the grid fits, Song tab has Send). Checked: 8 breaks
  put into beats.js (no ===, the scale not moving, between-beat notes not locking, no playing column, the mode
  not kept, a first visit in the Tracker, the bass not lower, sounds not added): all caught. All 10 in
  run_tests pass (First beats' sound saved with --update: the only change in songs_sound.json). The examples:
  most show greyed tracks in the Beat maker (they're not whole beats), as expected.
  Kuro tried it: "in beat mode you can't see what pattern you're editing or what patterns there are or the
  order". Added "The song:" above the grid: a button for each place in the order list (`00 01 00`), the one on
  the grid lit, the same pattern elsewhere outlined (changing it changes those too), the one playing ringed; a
  click goes there. In the beat maker test (lit, click, Copy these beats, the same pattern marked).
  (His kept song opened greyed: "Melody has notes between the beats": right, it isn't whole beats.)
  Kuro: "in both beat and tracker mode we need to be able to isolate a single track (or mute individual ones)
  eg in beat mode i just want to hear the drums while i work on them". The Tracker had M and S above each track;
  the Beat maker's tabs now have them too, the same settings (mute on one shows on the other), even while
  playing; a silent track's tab is crossed out. In the beat maker test. And: "later we need to do something
  about the beat maker when the tracker is more complicated... maybe just a popup warning?": in PLAN.
  Kuro: "on the drum beats tab you only see drums, but the others have little dots for other parts - why?" A dot
  sits on a row, and a drum row isn't a note (nor a note row a drum), so they'd mislead. Claude suggested a
  "who's playing" strip; Kuro: "let's try it". Under each beat's number, a mark for each other track in its
  tab's colour, lit when it has a note in that beat (read from the pattern itself, so greyed-out tracks count
  too), on every tab. In the beat maker test.
  Kuro: "we need some more beat examples - and let's separate them in the examples list beats vs tracker - and
  add a warning if you load a tracker one in beats mode, or flip to beat mode for a song that's too complicated
  ..., or it just loads the page in beats mode and the song is complicated". Three new songs by Claude, written
  as grid cells and made with the Beat maker's own code (headless Chrome, writeLane, read back the same): Robot
  Dance (C major, bpm 150, C C F G chords, claps, a fill), Night Drive (A minor pentatonic, bpm 120), Sad Robot
  (A minor, bpm 100, Am F C G, a harmony); checked: no two notes a semitone apart on a beat. Their sounds saved
  (--update: only the 4 Beat maker songs added). The Examples menu in two groups, "Beat maker songs" and
  "Tracker songs", sorted by the page itself: beatsMisfit(song) = null when every pattern the song plays fits the
  grid in some scale. The warning: a box "A Tracker song" (what the Beat maker shows, why this one doesn't fit:
  e.g. "Pattern 00: Bass has volumes or effects") with "Open it in the Tracker" and "Stay in the Beat maker";
  shown in the Beat maker after an example, Open..., an import (when its box closes), a Share link, switching to
  it, and opening the page in it; never while "Show me" runs. Test "beats warning" (the groups, each case, both
  buttons); 5 breaks put in: all caught. Also: the Examples menu kept narrow (its groups' indents made it wider
  and wrapped the top row), and switching to the Beat maker clears the Tracker's cursor line.
  Kuro: "the new beat examples are too complicated for beats (and it doesn't trigger the warning)". A bug: the
  grid only re-picked the scale when the pattern number changed, so a song opened on pattern 00 over another's
  pattern 00 stayed in the old scale (Robot Dance, Night Drive and Sad Robot all showed greyed out in C
  pentatonic), while the warning's check (any scale) said it fits. Test first (beats warning: each Beat maker
  song opens in its own scale, nothing greyed): failed; then fixed (the scale is checked at every drawing):
  passes.
  Kuro: "in beat mode there's no way to manage the order". Under "The song:", a row acting on the lit place:
  Play again and Remove (the Tracker's Repeat and Remove, the same code), ◀ Move and Move ▶ (swap with the
  place before / after; off at the ends), and + 16 more beats and Copy these beats moved up beside them. In the
  beat maker test (checked: Move broken on purpose is caught).
  Kuro: "but there's no way to add a specific pattern - i edited down the song to just pattern 2 and now i can't
  add pattern 1 - also having the pattern chooser down below separated from the song isn't right". A menu "+ Add
  after this…" in that row: 16 new beats, a copy of these beats, or any pattern the song has (marked "not in the
  song" when it's been removed), put in after the lit place; it replaces the two buttons. The ◀ Pattern ▶ row
  under the grid is gone (the song strip does it). In the beat maker test (pattern 02 removed, then added back).
  Kuro: "need a comment like the tracker mode has to explain the song is a list of patterns". Under the song
  strip: "The patterns, in the order they play (16 beats each). Click one to show it on the grid. A pattern can
  play more than once (outlined): changing it changes it every time it plays."
  Committed and pushed (cba746f; GitHub's run: all 10 passed).
- **"Show me" for the Beat maker (19 Dec).** Kuro: "let's do the show me for the beat maker". tour.js has a
  second guide, BEAT_STEPS (15 steps, about 110 s), run when Show me is pressed in the Beat maker (the Tracker's
  guide in the Tracker; it no longer switches mode). It clicks the real grid, lighting each square: New; the grid
  and tabs; Drums: kicks on beats 1 5 9 13, snares between, hats on the rest; listen; Bass (marks under the
  beat numbers); Melody (dots, C pentatonic can't clash); all together; S solo on Drums and off; Scale to A minor
  pentatonic (the same tune, sadder); + Add after this, a copy: pattern 01; a new ending there (click a note
  again to take it off); The song, ▶ Song; the end (Send, the Tracker). Test "beat tour" (in run_tests' "tour"):
  runs to the end, checks the song it made (the scale, order 00 01, every track fits, the drums, both endings,
  nothing left on solo) and that your song comes back.
  Committed and pushed (443d39d).
- **A fresh start link (19 Dec).** Kuro: "we need a way to launch the tracker fresh - if laptops get reused
  opening the main url might end you up with all weird settings, which isn't good for a coding club. So as well
  as the option to launch in beat mode, let's also have a defaults or fresh mode". `?fresh`: before the page
  loads its song, it forgets what the browser kept (the song with octave and step, the mode, the OLED and strip
  settings) and opens as a first visit (Beat maker, First beats; `?fresh&mode=tracker`: Tracker, Korobeiniki).
  Then "fresh" is taken out of the address (so a reload keeps the student's work, not wipes it), and the old
  song goes on the undo list (Undo brings it back). The club's link: .../tracker/?fresh. Test "fresh" (a
  weird state, ?fresh, the address, a reload keeps work, Undo, ?fresh&mode=tracker); checked: the mode not
  forgotten is caught.
- **The extras in the Beat maker (19 Dec).** Kuro: "beat mode needs the oled and led strip options too". On a
  laptop the Beat maker now shows the left column with only the extras (the OLED screen, the LED strip); its
  order list stays hidden (the song strip does that) and the instruments (right) too. On a phone the Extras tab
  already worked. In the beat maker test (the settings show, the order list doesn't, the pretend strip lights).
- **Traditional Beat maker songs, and a gap between repeated notes (19 Dec).** Kuro: "let's add some more beat
  examples - real songs so... public domain as always - nursery rhymes? folk songs?" Claude picked tunes whose
  every note is a whole beat in one of our scales (8 rows): Twinkle Twinkle Little Star (Ah! vous dirai-je,
  maman, France 1761; C major; verse, middle, verse with a harmony a third or so below), Mary Had a Little Lamb
  (US 1830s; C pentatonic; twice, then with a harmony), London Bridge (traditional English, the usual
  quarter-note version; C major), Au Clair de la Lune (traditional French, first part only: its second part
  goes below C4; C pentatonic). Considered and left: Frere Jacques (eighth notes and a low G), Old MacDonald and
  Amazing Grace (out of range), Row Row Row Your Boat (6/8), Happy Birthday (3/4). Each with a bass and drums,
  chords chosen so no two notes on a beat are a semitone apart (checked). By "traditional (...), arranged for
  Techno:bit".
  Twinkle's "C C G G" showed a problem: the same note on the next beat ran together into one long note (our
  instruments hold a steady volume: the band's old "no repeated note back-to-back" rule). Now writeLane puts a
  === on the beat's last row before a repeat (a 0.1 s gap at bpm 150) and readLane accepts exactly those. In the
  beat maker test (checked: no gap is caught). Night Drive's and Robot Dance's bass had repeats: rebuilt, they
  get the gaps (their sound changes: Kuro to hear before --update). First beats and Sad Robot had none.
  Kuro listened: "songs sound good, save them": --update (the 4 new songs added, Night Drive and Robot Dance
  changed).
  The Examples menu puts First beats first in its group.
- **The extras under the grid (19 Dec).** Kuro: "the oled and strips being to left of beats feels weird - it's
  fine in tracker mode but for beats let's put oled and strips below the beat box". setMode moves #extras (the
  OLED screen and LED strip settings, now two .extra boxes) under the grid in the Beat maker, side by side, and
  back into the left column in the Tracker; the Beat maker has the page's full width again. On a phone they're
  under the grid too, so the Beat maker hides the Extras tab. In the beat maker and phone tests.
- **The Beat maker: done (19 Dec).** Kuro tried it: "i'm happy with it and it works like makecode nicely - we
  can remove from plan now". Off the plan (the LED strip's leftovers are step 1 now).
  Also dropped: selecting and copying blocks by touch on a phone. Kuro: "later tracker on phone selecting
  copying etc - don't need that remove it".
  And the LED strip: "rainbow is fine as is, don't need to pick colours, do need wiring pics": the rainbow
  choosing a track and picking instrument colours by hand are off the plan; the wiring picture stays.
- **The LED strip: a wiring picture, and the strip done (19 Dec).** `single/docs/strip_wiring.svg`, drawn like the
  speaker's: 3V to +, GND to GND, pin 1 to DIN at the strip's input end (the arrows point away from it), our
  wires' colours, "go by the labels". In `single/README.md` under the strip's table. The LED strip is off the plan.
- **Headphones (19 Dec).** Kuro: "we shold also show how to hook up wired headphones - very similar to a speaker
  but worth explaining". A "Headphones" section in `single/README.md` and `single/docs/headphones_wiring.svg`:
  GND to the sleeve, pin 0 to the tip (left ear; grip tip and ring for both), hold them away from your ears first
  (no volume knob), and a 4-part headset plug has GND on its 2nd ring (the sleeve is the microphone).
- **The OLED screen: a wiring picture (19 Dec).** Kuro: "yep let's show hwe wiring for that too".
  `single/docs/oled_wiring.svg`, under the screen's table in `single/README.md`: the micro:bit in an edge connector
  breakout, 4 jumper wires (3V to VCC, GND to GND, 19 to SCL, 20 to SDA), "go by the labels" (breakouts and
  screens differ in pin order and names).
- **The coding club, and a Beat maker planned (19 Dec).** Kuro used the tracker at the club (the CCC project):
  "showing the demo songs worked great (very quiet in a class of kids, but crocodile clips and headphones sorted
  that and was a cool hardware demo). However nobody got how to make their own tunes, not even the assistants
  using the 'show me' -- not in like 5mins of just playing". What they do get is MakeCode's melody editor (8
  beats x 8 notes). Planned (PLAN step 1): a Beat maker mode, a grid per track with the others faded behind.
  Kuro's choices: "16 but fill a whole 64-row track (if people want those sub-beat timings, they need the full
  track)"; "lets offer different scales"; "simpler wins at least to start with" (drums on the same kind of
  grid); "i like a mode too". Pentatonic explained: C major without F and B, the two notes a semitone from a
  neighbour, so no two notes rub (the band's "no semitone rubs" rule); A minor is C major's notes from A.
  Then the small things, Claude's suggestions, Kuro: "yes add them to the plan": a Tracker | Beat maker switch at
  the top (first visit opens Beat maker, then remembered; `?mode=beats` for the club); tabs Melody, Harmony,
  Bass, Drums; colours by row like MakeCode, other tracks as faded dots; the 8 rows of each of the 4 scales
  (in PLAN).
- **Tests, steps 6-8: the band, GitHub, the rules (18 Dec).** Kuro: "let's finish the rest of the tests now".
  Step 6: `tests/check_band.py` (in run_tests as "band", quick, 5 s): each of the 6 tunes through the band's own
  tools: check_tune finds no problems; xm_to_program (from korobeiniki.py, or manic_miner.py for the noise) makes
  the live program again, the same apart from line endings; mock_microbit matches. Checked: one note changed in
  canon.py: caught twice (the program differs, the pretend run's pattern differs); put back. Step 7:
  `.github/workflows/tests.yml`: on every push to main and every pull request, Ubuntu with Python 3 and Node 22
  (Chrome is already there), `python tests/run_tests.py`; a failure keeps `tests/failures/` as a download;
  read-only permissions. A badge on the README. GitHub checks files out as git stores them (LF), while this PC
  has 10 files with CRLF (the band programs, main.py, player.js...), so before pushing every test was run in an
  all-LF clone (with today's changes): 9 of 10 passed; check_band failed only because Python on Windows writes
  CRLF, so it now compares line endings aside. Step 8: CLAUDE.md's rules: run the tests before handing over; a
  feature comes with a test, a bug fix with a test that would have caught it, and a new test is checked by
  breaking the thing on purpose; a failing test is never made to pass by changing what it expects unless the
  change is on purpose (said so; a sound: `--update` after Kuro has heard it); check GitHub's run after a push.
  `tests/README.md`: how to run them, what each checks, `--update`, what they can't check; linked from the
  README (a Tests section), single/README (its "The tests" are the phase-1 board experiments) and
  tracker/README.
  The first run on GitHub (pushed 18 Dec, 21:08): 9 of 10 passed; "page" failed because Chrome took over 10 s
  to start on the fresh machine (browser.js waited 10 s for it); "tour", started later, passed. browser.js now
  waits up to a minute and says if Chrome quit instead.
  The second run (21:13, e41246b): all 10 passed on GitHub (213 s); the badge is green. Tests: off the plan.
- **Tests, step 5: the page (18 Dec).** `tests/page_tests.js` (Node.js, nothing to install) drives the tracker
  page in a hidden, muted Chrome (`tests/browser.js`: `--headless=new --mute-audio`, its own empty profile, over
  Chrome's debugging port). 11 tests: loads (no errors, the Examples menu, the meter fits); every example plays;
  keys (notes, ===, an instrument, moving, Delete, undo, redo); the number boxes (too big, too small, 0, nonsense);
  Save song.py then Open… it, and song.bin is the song compiled; the song kept after a reload; Share's link opens
  the same song, a cut-short link says so and keeps yours; Download .hex holds main.py and song.bin, and oled.py
  or strip.py only when picked (read back out of the hex); the OLED and strip one at a time, the meter counts
  each, the pretend ones light; the phone (tabs, the same top on each, 4 tracks fit, the note pad); and "Show me"
  to the end (2 minutes) with your song back after. A failure saves a screenshot in `tests/failures/` (in
  .gitignore). In run_tests as "page" (24 s) and "tour" (124 s), both slow. **It found a real bug:** typing 0 in
  a number box gave the usual value (speed 6, rows 64, bpm 125), not the lowest (`Math.round(n) || 6` treats 0
  as "nothing typed"). Fixed: one function, `numberIn`, for all 7 boxes: empty or nonsense gets the usual value,
  any number (0 too) is kept in range. Checked: a break put into the page for each test (the Examples menu one
  short, play doing nothing, redo not redoing, the 0 bug back, Open… changing only the bpm, the song not kept,
  Share changing the bpm, the hex without strip.py, the meter not counting strip.py, the pad's Clear doing
  nothing): each caught by its test. The meter one was missed at first: the test only checked the OLED's file;
  now it checks the strip's too. All 9 in run_tests pass (220 s).
- **Tests, step 4: the compilers' messages (18 Dec).** `tests/check_song_errors.py` (in run_tests as "song
  errors", quick): a small good song and 27 mistakes, each one change to it (a bad first line, a version from the
  future, bpm and speed out of range, instruments with no name, written twice, a wave that doesn't exist, duty on
  a noise, envelopes with two | or nothing after it, no order list, a pattern played but not written, restart past
  the end, rows past the end or out of order, a cell missing a part, a bad note, instrument, volume or effect, an
  unknown word). Each: compile_song.py's message as expected, naming the line; song.js's exactly the same (only
  "too new for this tracker", where Python says "compiler": the page is a tracker). Written by first printing
  what each compiler says (`--show`) and reading every message: all were clear. One case was wrong, not the
  compiler: `wave square` with no number is allowed (duty 50), so the case is now two numbers. Checked: one
  message changed in song.js only is caught.
- **Tests, step 3: every song (18 Dec).** `tests/check_songs.py` (in run_tests as "songs", 24 s): the 12
  examples and 12 imports (the band's 6 .xm; the 4 CityXen .mod in tracker/mods, never tested before; check_import's
  test.mod and test.xm), each imported as the importer does by itself (the busiest 4 channels, its guesses, plain
  squares). For each: compile_song.py and song.js make the same song.bin; it fits (files and memory counted as the
  tracker's meter does, its numbers read from tracker.js; the examples must fit; all 24 do); the player run on the
  PC once round, a SHA-256 of every sample saved in `tests/songs_sound.json` with the bytes, samples and fits.
  The noise is seeded, so the same every run. A sound changed on purpose: `python tests/run_tests.py --update`
  (passed on to the tests in tests/), and the JSON's diff shows which songs changed. Checked by breaking things:
  a saved fingerprint changed (canon reported); song.js packing the speed wrong (every song: "song.js makes a
  different song.bin"); the player 1 quieter (`LOUDEST` 30: all 24 "sound has changed"); an example with bpm 999
  (the compiler's own message, with its line). The band imports run 3,200,000 samples: 64 patterns x 32 rows x
  0.2 s, their real length. All 6 tests pass in 79 s.
- **Tests, steps 1-2: one command (18 Dec).** `tests/run_tests.py`: a list of tests (name, folder, command, slow
  or not, what it checks); runs each, prints PASS / FAIL and the time, and for a failure the end of what the test
  printed; a summary; exit code 1 if anything failed (for GitHub Actions later). `--quick` skips the slow ones; a
  word picks tests by name. The 5 checks we had are its first tests: all pass in 58 s (`--quick`: 2 s). Checked: a
  test made to fail shows FAIL with its output and exit code 1; a word matching nothing lists the tests. (A first
  try overwrote the "running" line with `\r`, which prints twice where the output isn't a terminal, as on GitHub:
  now one line per test.)
- **Tests: the plan (18 Dec).** Claude's outline: a `tests/` folder and one command, the checks we have, every
  song's sound saved as a fingerprint, compiler error tests, page tests in headless Chrome, the band's tools,
  GitHub Actions on every push, rules in CLAUDE.md. Kuro: "all the song compiles - the examples plus imports?":
  yes: the examples, the band's .xm, the 4 CityXen .mod in tracker/mods (not tested at all so far), the import
  check's test files; each compiled (Python and JavaScript, the same bytes), checked it fits, and its sound
  saved. Kuro: "yes write it into the plan". In PLAN.md, step 1.
- **The tracker on a phone: the note pad (18 Dec).** Kuro: "let's just do the onscreen note pad and update the
  cursor - select/copy blocks can go later in like stage 4". Under the pattern on a small screen: a little piano
  (7 white keys, the 5 black ones above, in a 14-column grid), octave − / +, instrument − / + with its name, ===,
  Clear, ↑ / ↓. The keyboard and the pad share the same code (typeNote, typeStop, clearField, setOctave, split out
  of the key handler), so they can't drift apart. The cursor line on a small screen says "tap a key on the note
  pad", and changes back when the window grows. Checked headless (muted): C E G, octave +, C, === went into rows
  0-4 as the keyboard would put them; Clear, ↑, Inst + and undo; no pad on a laptop; the tour, the strip test and
  the number boxes still pass. Select / copy by touch: PLAN step 3. The phone work comes off the plan.
- **Next after the phone: tests (18 Dec, planned).** Kuro: "after we sort the tracker on phone, I think it's time we
  added tests to this project - both web tracker and player are now pretty useful, so let's protect them with
  tests". In PLAN.md (step 2): one command for every check, page tests in the repo, the player's own tests,
  GitHub Actions on every push, docs.
- **Plan updates (18 Dec).** Kuro: "it works on the phone. don't need the chenging patterm from pattern tab, on
  song tab is fine"; "rainbow works fine now, we tested the strips, oled and led can't be on at same tme now". Off
  the plan: trying the phone layout on a real phone (done), changing pattern from the Pattern tab (the Song tab's
  order list is fine), the rainbow flicker, the M5Stack strip check, and the stutter with the OLED and the strip
  together (they can't both be on now: the tracker takes one extra at a time).
- **The tracker on a phone: the first pass (18 Dec).** Kuro: "the web tracker on a phone screen - it's too wide and
  the actual tracks don't show ... not all students have access to a big tablet or laptop, so we should try and
  make it functional as an editor and player at least - ideas?". Headless at 390x844: the page was 581 wide and
  the pattern's column 0 wide (the two side panels took it all). Offered: tabs, short cells, a note pad, play
  buttons in reach; phone limits (WebUSB on Android Chrome only; an iPhone's silent switch mutes the page). Kuro:
  "yep good plan start it". Done, in style.css only for narrow screens (laptops unchanged, checked at 1400): up to
  900 px wide, one panel at a time with tabs at the bottom (Pattern, Song, Instruments, Extras; body's data-tab),
  the play buttons, stop, undo and redo always at the top, the header, title and Send on the Song tab; up to 560
  px, short cells (note and instrument: the spaces between a cell's parts are now spans, hidden with their part;
  the cursor finds its part by data-f, not position) and the track names as just numbers; inputs at 16px (an
  iPhone zooms in on smaller). Checked headless (muted) at 390x844 and 768x1024, every tab; the strip test and
  the "Show me" tour still pass. Next: the note pad (PLAN). Kuro, in a small desktop window: "works ... only
  issue on default tracks screen you can't see what song is selected / playing - or which pattern/order". So a
  line at the top of the Pattern tab (small screens only): "▶ playing · Korobeiniki · order 01 · pattern 01",
  following the song as it plays. Checked headless: still, playing, stopped; hidden on a laptop.
  Then Kuro: "only song says 'technobit' at the top, and onyly page with help, plus the play buttons jump around
  for the song page compared to others - let's have a standard top section with technobit title and help, then
  song controls, then sone name/pattern". Now every tab starts the same: the title and Help, the play buttons,
  the song line; the files, title boxes and micro:bit buttons follow on the Song tab only. The top bars were
  regrouped (#toprow: header + #files; #playrow: #transport + #boardbar), so on a small screen the wrappers step
  aside (`display: contents`) and CSS `order` puts the parts in that order; a laptop looks the same as before
  (checked at 1400). (A first try named the wrappers' class "bar", which the grid already uses for a bar's
  first row: renamed "topbar".)
- **LED strip: the clips matter (18 Dec).** Kuro, with new 3-pin JST-to-wire leads: "only red was showing again -
  but I realised i'd pulled the cros clips off the board a bit, touching but now a big contact - making them clip
  on better fixed it". So the red-only strip (17 Dec) was the clips: a poor contact loses voltage, red needs the
  least. In the docs: clip firmly onto the rings.
- **Next: an LED strip (17 Dec, planned).** Kuro: "having the oled for the tracker is great - but it needs a
  breadboard and breadouts - led strips only need croc clips - sowhat are a couple of fx we could have on our
  tracker that uses them - single strip, max 10 leds, can choose single effect (and can still separately choose
  oled fx)". Offered: level meter, note rainbow, beat chaser, track colours. Kuro: "level meter, note rainbow....
  and like first 4 leds only, each instrument has own colours, lights up when being player - make sense? plus we
  preview on web tracker". Planned in PLAN.md (item 2): data on pin 1, power 3V/GND, dim; a board test first.
  Then: "leds can also be off (and so can save space on downloaded code like with oled"; the instrument colours
  "for now the spmple version (think about picking in plan)": made from the instrument; picking by hand later.
- **Next: play together (13 Dec, planned).** Kuro: "we could borrow from the band idea - radio controlled multiple
  devices playing - but because each device has 4 tracks just doing it with a friend works with 2 of them, more is
  just a bonus - plan that pls". Planned in PLAN.md (each board its own 4-track part, board 1 leads by radio as the
  band's conductor does; a board test first), with questions for Kuro. His answers: "extra boards can choose -
  either extra tracks or the same to make things louder"; "max 16 tracks, for 4 boards"; "radio group is seleceted
  in code / web tracker"; "oled - yes each board can have or not have oled so we need to support that". Plan
  updated: 4 parts of 4 tracks, each board sent its part with its own settings (part, lead/follow, group, OLED).
  Choosing on the board too (every part on every board: only small songs fit)? Kuro: "tracker only".
- **LED strips dropped (13 Dec):** Kuro: "So we don't ned to plan for LED strips". Taken off the plan.
- **The player's garbage left as it is (13 Dec):** the player makes a memoryview slice a voice a frame (~1,000 a
  second), so MicroPython clears up about once a second (~4 ms, the frame after comes late: most of the ~1%
  lateness measured). Fixes (slices made once and kept: memory; copying without slicing: AudioFrame.copyfrom wants
  a whole object) cost more than they'd gain. Kuro: "i'm not noticing it, so the gc is working well enough remove
  from plan".
- **Checked by Kuro (13 Dec):** the phone page fits ("phone is fixed"), the QR code fits its box after a fix
  (the box is at most 900 wide; the code was sized from the window), and the effects: "this is seriously cool for
  a cheap microcrontroller and a a $5 screen".
- **OLED: three more effects, one effect at a time; the tracker's header in two rows; the phone page fits (13 Dec).**
  Kuro: "yes but - let's limit it to one effect at a time on the board - simplifies things".
  - **One effect a board:** `oled.py` has `EFFECT = "tracker"` (tracker, bars, notes, waves or scope); the logo
    switching is gone. The beat flash stays an extra on top of any effect. 10 ready-made copies (each effect, with
    and without the flash), 4.3-6.0 KB. Found and fixed: the full `oled.py` ran every effect's drawing in `step()`
    (the copies only worked because the others were cut out): each now checks it's the EFFECT.
  - **Notes:** a heart-monitor sweep: every 30 ms one new column (a dot for each track's note, the song's lowest
    note at the bottom, highest at the top) and 3 blank columns ahead of it; only those 4 columns are sent (25 bytes,
    the screen's own "these columns, these pages" window), so it costs almost nothing to send.
  - **Waves:** 4 windows of 30 columns: the first 30 samples of each track's sound (4 ms), scaled by its volume,
    joined up as lines. **Scope:** the frame just made for the speaker and the one before (64 samples); it starts
    where the sound first rises through the middle (a trigger), 32 samples at 4 columns each. Both redraw the 6 blue
    pages (768 bytes) at most every 40 ms.
  - **The player** now shares `voice_sound` (each voice's sound) and `now[4]` (the frame just made): one list item
    a frame. check_tracker: all songs the same sound.
  - **Memory** (Canon, the page's files; 26.6 KB free with no screen): notes 4.8 KB (+flash 6.0), waves 4.9 (6.1),
    scope 5.2 (6.3), bars 7.5, tracker 11.6. **On the board, silent, Canon right through** (expected 57.6 s): notes
    57.6 s, scope 57.8, waves+flash 58.2: no errors (the tracker view was 58.3-58.4).
  - **The page:** Shows: off / tracker view / level bars / notes / waves / scope. player.js also records each
    voice's note, loudness (out of 4096: voice_level is exactly that / 4096) and sound every frame, for the pretend
    screen. `check_oled.py` rewritten: per song (noise swapped for triangle, both sides), what the player shares
    each frame is the same in player.js; oled.js draws the same pages as oled.py for every effect, each side from
    its own run of the song; all 10 board copies draw what the full oled.py draws. All same; a deliberately broken
    waves and scope drawing are caught. Headless page test: each effect draws while playing, the meter counts each.
  - **The header** (Kuro: "the top menu row wraps on any reasonable size window - let's split it up - move the
    title/trak info below the gile/help stuff"): Title, By, bpm and speed have their own row; at 1280 wide the top
    row fits.
  - **The phone page** (Kuro: "qr share basically works: bit fiddly with the huge qr but to be expected, but the
    phone page is too wide"): the tracker underneath made the phone's page as wide as the tracker; now it's hidden
    while the phone page shows (the page is 390 wide on a 390 screen in the emulator).
- **OLED checked on Kuro's screen (13 Dec):** "the oled stuff works on my hardware - so move onto the other fx".
- **Share: taking a song home with a QR code (13 Dec).** Kuro: "If a student makes a cool song, they need to be
  able to save it and take it home". Talked through: Pastebin (Kuro: "13+ is an issue"); the song inside a link
  (too long to write down: Kuro wants "a url that can be written down or shown in a QR code"); a save button on a
  public site (Kuro: "an invite to ddos or getting banned for using too much storage"); USB sticks (Kuro: "I'm not
  plugging any USB storage device that's been in to one into my personal laptop"); school accounts (none: the
  club only uses the school's rooms and laptops). Chosen: the song inside the link, shown as a QR code; whoever
  picks the child up scans it, the phone shows the song and sends the link on to the home computer. Kuro: "go for it".
  - **`tracker/share.js`:** the song's text, each pattern a track at a time without row numbers (a track's cells
    repeat: deflate finds them; the row numbers alone cost ~40%), squeezed with deflate-raw (the browser's
    CompressionStream), written in 43 characters (0-9 A-Z $*+-./:, 3 for 2 bytes) that a QR code stores in its
    alphanumeric mode (5.5 bits each instead of 8). Link: `https://mtg101.github.io/Techno-bit/tracker/#1...` (1 =
    the packing's version: old links must keep working). Sizes: plain text deflated was 1.4-2.5 KB (QR version
    ~40, too dense); now 1,150-1,560 characters, QR versions 20-24 (97-113 squares), Canon 1,606 with the address.
  - **The page:** **Share…** (top) shows the QR code (as big as fits, white border) and Copy link; a song too big
    for one code says so. Opening a link: on a computer the song opens in the tracker (Undo brings back the one you
    had; the `#...` is taken out of the address so a reload doesn't open it over your changes); on a phone or tablet
    (no hover, coarse pointer) a simple page: the title, ▶ Play / ■ Stop, **Send this link to your computer** (the
    phone's share menu; otherwise the link is copied), and "Open the tracker here anyway". The QR library:
    qrcode-generator 1.4.4 (Kazuhiko Arase, MIT), `tracker/lib/qrcode.js`, credited in `lib/LICENSES.txt`.
  - **Checked:** check_tracker now also packs every song into a link and back: all the same (with the every-effect
    test song). Headless, muted: Canon's QR code from a screenshot read back by a QR reader (zxing-cpp, in a
    scratch venv) as exactly the link, even shrunk to 35%; a computer opens the link (Canon, the address cleaned,
    Undo gives back Korobeiniki, a reload keeps it); a link cut short says so and changes nothing; a phone gets the
    song page, plays, and "open the tracker" works; no errors. Not yet: a real phone scanning a real screen.
- **OLED, steps 4 and 5: the tracker's OLED option, the pretend screen, the docs (13 Dec).**
  - **The page:** "OLED screen" under the order list: Shows (off / tracker view / level bars / both) and "Beat
    flash on track 1-4". A page setting kept in the browser (`technobit-oled`), not in the song. Send, Download
    .hex and Save player add the chosen `oled.py` from `board_oled.js` (the flash's track set in its
    `FLASH_TRACK=4` line). The meter counts its file chunks and its memory (measured on the board with Canon, the
    page's real files: tracker 11.8 KB, +flash 12.2, bars 7.9, +flash 9.1, both 15.7, all 16.6; 27.0 KB free with
    no screen).
  - **The meter's memory limits moved** from 33/40 KB to 38/44 KB (fits / might not fit): in the meter's own
    numbers (sounds + song.bin + 7 KB, + the screen), Carol with every effect is 37.4 KB and played right through;
    Canon with every effect 41.1 KB started with 10 KB still free; Korobeiniki, Maoz Tzur and Canon with the
    tracker view (36.0-36.9) played through. With the old limits Korobeiniki + every effect said "too big".
    (Korobeiniki + every effect is still too big for the files: 102%.)
  - **The pretend screen** (`tracker/oled.js`): a copy of oled.py's drawing (same letters, pages, bytes), drawn
    on a canvas, yellow and blue, dimmer with the flash's brightness. While the song plays it follows the board:
    a new tracker picture each row, bars every 30 ms, the flash fading every 15 ms; clicking it is the logo.
    Stopped: the title and the pattern at the cursor. `player.js` now also records each voice's bar height every
    frame (0-48, as oled.py works it out from `voice_note`/`voice_level`): the sound is untouched (check_tracker:
    all songs the same).
  - **`single/tools/check_oled.py`** (new), for every song: (1) player.js's heights = the board player's, every
    frame; (2) oled.js draws the same pages as oled.py at every row of the song, for the bars (the board's heights
    every 8 frames), the logo switch, and the flash's brightness; (3) each of the six shortened board copies puts
    the same dots on a pretend SSD1306 as the full oled.py. All same; and a deliberately broken oled.js is caught.
  - **Page test** (headless, muted): the panel, the meter (files 66% -> 96% with tracker+flash), the hex builds with
    `oled.py` in it (and refuses when too big), the screen draws while playing, a click switches to the bars, the
    setting comes back after a reload, no errors.
  - **Docs:** `single/README.md` "An OLED screen (optional)": the screen, wiring (VCC 3V, GND 0V, SCL pin 19, SDA
    pin 20), the effects, putting it on from the tracker, how it works, the font's credit. The tracker's README
    and Help, the front README, CLAUDE.md's layout and checks. Links checked.
- **OLED, step 3: level bars, the beat flash, the logo; only the chosen effects go on the board (13 Dec).**
  Kuro: "commit and sync, then do steps 3 then 4 then 5, then i'll check everything".
  - **Level bars** (`[bars]`): one bar per voice in the blue part, as tall as the voice's volume (when it has a
    note), falling 3 dots a picture when it's quieter, with a peak dot that falls 1; ~30 pictures a second; only
    the pages that changed are rebuilt (each bar's 45 possible bytes made once, up front).
  - **Beat flash** (`[flash]`): a note on track `FLASH_TRACK` (4, the drums) turns the screen's brightness full
    up, then it fades back to dim (one 3-byte command every 15 ms): costs almost nothing to send.
  - **The logo** (`[logo]`, only when there are two effects): touch it to switch between the tracker view and
    the bars.
  - **Fitting the file space:** with all of it, `oled.py` shortened was 9.3 KB, too much beside a song. Made
    smaller: the letters only capitals, digits and signs (64, lowercase shown as capitals), the shortener also
    renames our own `self.` names, and bytes are written densely. Then Kuro chose (asked: everything in, or only
    the effects picked): "Only chosen effects (Recommended)". `oled.py` has `# [tracker]` ... `# [end]` markers
    (they nest: `# [tracker flash]` = kept if either is picked); `make_editor_copy.py` cuts out what isn't picked
    and writes the six ready-made shortened copies to `tracker/board_oled.js` for the page (`--check` checks it).
    Sizes: tracker 5.4 KB, tracker+flash 5.9, bars 4.5, bars+flash 5.4, tracker+bars 6.7, all 7.1. So a song gets
    ~5.7 KB with the tracker view alone, ~4.5 KB with everything (none: ~12 KB).
  - **Memory, the order that works** (Canon failed with MemoryErrors in every earlier order): `import oled`
    first, while memory is in one piece; the first `play()` generator made before the sounds are drawn; the screen
    started after the sounds, then a clean-up. Measured with Canon (page's real files; 27.0 KB free with no
    screen): oled.py loaded + screen started costs tracker 11.8 KB, tracker+flash 12.2, bars 7.9, bars+flash 9.1,
    tracker+bars 15.7, all 16.6 (the tracker part grows a little with the song).
  - **Checked:** on the PC (pretend screen, pictures saved): bars rise and fall, the flash goes 255 then fades to
    32, the logo switches; all six copies draw exactly what the full `oled.py` draws (Canon). On the board, silent,
    once through, the page's real files: Korobeiniki tracker+flash 58.3 s (expected 57.6), Carol tracker+bars+flash
    40.4 s (40.5), Maoz Tzur tracker 81.0 s (80.0), Canon tracker+flash 58.4 s: no errors, 18-24 KB free.
    check_tracker: all songs the same sound; `make_editor_copy.py --check` passes. The board is left with the
    quiet program.
- **OLED, step 2: `oled.py`, the yellow strip and the tracker view (13 Dec).** Kuro: "yes, onto step 2"
  (and PLAN cut down to the OLED work: "we just need to do this oled stuff and we've basically got what we need
  for now").
  - **`single/player/oled.py`** (new): `start()` sets up I2C on pins 19/20 and finds the screen (0x3C or 0x3D;
    none: no screen, the song plays on); `Screen.step()`, called by main.py's loop, does one small thing: draws
    a new picture when a new row has started and the last one is all sent, or sends one piece (a "go to page p"
    command, or 32 bytes of a page: the 0x40 trick from the board test). Only changed pages are sent; a fast
    song skips rows rather than lag. A failed send sets the screen up again; 20 in a row and it's left alone.
    The yellow strip: the title (page 0), "pos 03/09  pat 03" (page 1, when it changes). The blue: 6 rows, the
    playing row third and lit (dark letters on a bar), "30 ... ... F#3 C-4". The letters: the breadboard
    project's glcdfont (Tinkertanker, MIT, credited).
  - **Slow Python, measured on the board (no song playing):** a plain loop step ~18 us; no
    `@micropython.native`/`viper` in this build (SyntaxError). The first `draw()` (6 lines, letter by letter)
    took 47 ms; a row's cells as text 3 ms, a line of text 3.4 ms. With the song, ~90-124 ms a picture, ~5 a
    second. Now: each letter's 6 columns (and a lit copy) made once; each note's dots (" C-4") made the first
    time and kept; a row is ~9 pieces joined (`b"".join` wants bytes, not bytearray); a row on screen keeps its
    page and just moves up a line, so a new row draws only the row coming in and the lit one: 7-10 ms a picture
    (no song), 575 pictures for Canon's 575 rows.
  - **Memory:** everything a picture needs is made once and reused (lists, the "go to page" commands, padding,
    digits), as garbage brings clean-ups (4.4 ms, which the sound can't interrupt) and, as memory breaks up,
    MemoryErrors (seen: 584, 776 and 1,024 bytes asked for and not found). main.py now imports `oled` first
    (compiling it needs room), makes the first `play()` generator before the sounds are drawn (it's one ~776-byte
    block), and starts the screen after the sounds (its lists kept small: row places sized to the pattern, the
    note pictures two lists of 98). Canon with the screen: 19 KB free. Measured: drawing makes ~1 KB of garbage
    a picture (79 clean-ups during drawing in Canon); the player makes some too (a memoryview slice a voice a
    frame), which is why it already cleans up about once a second without a screen.
  - **Space:** `oled.py` is 15 KB with its comments, 6.2 KB shortened (`shorten()` now takes `also_keep`, for
    `start` and `step`, and `first_line`). The full player + oled.py + a song doesn't fit the 20 KB; the
    shortened player (8.9 KB) + shortened oled.py + Canon does.
  - **Checked:** a PC run of oled.py with a pretend SSD1306 (the real song reader, pictures saved): right. On the
    board, silent, Canon: 575 pictures, 0 misses, ~1.5% late (870 ms in 58 s). **Listening test** (speaker on,
    1-2-1-2, 1 = no screen, 2 = the tracker view): Kuro: "no difference I can hear between 1 and 2". The board:
    late 41, 236, 243, 203 ms: the third run (no screen) as late as the screen runs, so the lateness after the
    first run is the player's own clean-ups, not the screen. check_tracker: all 13 songs the same sound. The
    "freeze at start-up" came back twice, each time after a run had broken off (MemoryError) while sending to the
    screen; flashing again cleared it.
- **OLED, step 1: the player makes room for a screen (13 Dec).** Kuro: "commit and sync then plan", then "yes go
  ahead with step 1" (the plan: `oled.py` beside `main.py`, only the effects picked; the tracker view, level bars,
  beat flash first; a pretend screen in the tracker; a page/board pixel check).
  - `main.py`: `audio.play(play(), wait=False)`, then `while audio.is_playing():` the main loop calls
    `screen.step()` (or sleeps 20 ms with no screen). `now` = [order position, pattern, row, rows started],
    `voice_note` and `voice_level` (play()'s `note` and `scale`, now shared lists, reset in place each start).
    Before the song: `import oled` and `screen = oled.start(song, now, voice_note, voice_level)`; no `oled.py`,
    no screen. check_tracker's pretend `audio` gets `is_playing()`.
  - **Checked:** check_tracker: all 13 songs the same sound, the shortened player too (it keeps `oled`,
    `start`, `step`: module and attribute names aren't renamed); board_player.js 8,716 bytes (was 8,416).
    On the board, silent (speaker off), Canon right through: 14,062 frames in 57,456 ms (on time), 69 frames
    over 2.5 ms (63 before), 1,569 waits over 6.5 ms (1,531): the same as before.
- **OLED: how much screen fits beside the sound, a board test (13 Dec).** Kuro: "i'd like to add the option to
  support having an oled display things as a tune plays", effects to pick from ("tracker view seems obvious, then
  react to volume per track... waveforms even?"); "yes same oled, start with the board test". The test (in the
  scratchpad, not kept): the real player playing Canon (the heaviest song) with the speaker off, 15 s a run,
  streaming two test pictures to the screen; "late" = how much longer the frames took than they last (gaps).
  - **I2C:** about 26 us a byte at 400 kHz (8 bytes 0.34 ms, 64 bytes 1.8 ms, 128 bytes 3.4 ms, the whole 1,024
    25-26 ms). This MicroPython can't assign to a slice (bytearray or memoryview), so a piece is sent straight
    from the picture: the byte before it is set to 0x40 ("pixels follow") for the write, then put back.
  - **Sent from inside the sound generator** (before each frame): 8 bytes a frame kept time, 16 was 72-98 ms
    late, 32 100, 64 474, 96 broke down (and the screen stopped answering). Bursts (128 every 8 frames, 256
    every 16) were worse. The speaker asks unevenly, sometimes twice close together: work in the generator
    delays the second.
  - **Sent from the main program** while `audio.play(play(), wait=False)` plays (MicroPython runs the generator
    whenever the speaker asks, between the main program's steps): 16-byte pieces gave the screen 12 KB/s (28 ms
    late), 32 -> 16 KB/s (41 ms), 64 -> 20 KB/s (62 ms), 128 -> 22.6 KB/s (249 ms); none: 0 and -11 ms. So the
    plan: the generator only makes sound; the main program draws and sends the screen in pieces of ~32 bytes,
    ~16 full pictures a second at most, and the effects send only what changed.
  - Twice the test hung before printing anything after a restart (once after the screen stopped answering);
    a run straight after was fine. Pins 19/20 can't be driven by hand to free the wires ("Pin 19 in i2c mode").
    To watch for: the real version mustn't let a missing or stuck screen stop the song.
  - **Listening test** (speaker on; Canon's start 4 times, 20 s each, LEDs "1" no screen, "2" the screen
    streaming 32-byte pieces from the main program, B stops): Kuro: "no difference I can hear between 1 and 2".
    The board agrees: late 13 and 31 ms without the screen, 36 with it (20 s runs): within the runs' own spread.
  - **The start-up freeze, found:** it happens when the program is stopped (Ctrl-C over USB) while it plays and
    sends to the screen, and then MicroPython restarts: the board stops answering, even over USB, until it's
    flashed or reset. Letting the program run from the flash, untouched, is fine. A student pressing B doesn't
    do this, but our test scripts must not interrupt it (flash, then only listen).
- **Songs to try Import on: four CityXen mods (13 Dec).** Kuro: "lets find some original 4track mods we can
  test - ideally a few that we are allowed to include (license) in our repo". The Mod Archive (licence per song)
  and OpenGameArt refuse automated downloads; CityXen's [github.com/cityxen/mods](https://github.com/cityxen/mods)
  says "You may use these MODS freely, but please credit CityXen (CXN)". Its four small chiptunes (5-13 KB, 4
  channels) are in `tracker/mods/` with a README crediting CityXen (their two big ones, 470 and 600 KB, left out).
  - **What they showed:** the pitch measuring is right on real files: CityXen's samples loop every 42 samples,
    so in the original a C plays as a G, and the page's shift is -5 (the same for a 40-sample loop with finetune
    -1: -4). One fix: the artist put a credit in the first sample's name ("deadline/cityxen 2020") on two
    samples at once, so two instruments got the same name. Now a sample with no name, or a name another one
    also has, is called after its stand-in ("kick"), and a taken name gets a number ("kick2"); the report says
    "kick (on C-4)" instead of "kick is kick".
  - **Checked:** each imports with the guesses (bass, lead, kick, snare, hat), plays right through on the
    pretend player, and fits: memory 16.7-22.7 KB (33 fits), song.bin 1.3-4.1 KB. check_import.py: the importer
    works. A listening page for Kuro (renders next to links to CityXen's videos) in the scratchpad.
  - **A first step in the Import box (13 Dec).** Kuro: "when you press import it jumps right to the file picker,
    and only after that guides you - be good to have a first guide screen explaining this is a way to import pro
    and fast tracker mods etc". Import… now opens the box on a step that says what .mod (ProTracker, Amiga) and
    .xm (FastTracker 2, PC) are, the three steps (channels, instruments, import), with **Choose a .mod or .xm
    file…** and a menu of CityXen's four songs (fetched from `mods/`: works online or from a local server; a page
    opened as a file can't fetch, so it says to choose the file instead). A file that isn't a song shows its error
    on that step. Headless (muted, over a local server): both routes, Back, Import, play, the error, no errors.
    Also: a name cut to 16 letters no longer ends in "_".
- **Import, stage 2: a stand-in for each sample (13 Dec).** Kuro: "ok back to importing then", then "yes go
  ahead" to the plan.
  - **The Import box has a second step, Instruments:** a row for each instrument the picked channels play:
    ▶ original (the real sample from the file, at the pitch the song plays it, looping ones going round), ours
    (a menu of every instrument in the sets, or a plain square), Shift (-24 to +24 semitones), Drum (its notes
    all become C-4), ▶ ours. Back goes to the channels. The imported instruments keep the samples' names; the
    report says what each became ("BassDrum is kick (on C-4), slap_bass is bass (-12)").
  - **The guess (import.js `guess`):** first the name (kick/BD, snare/SD, open hat, hat/HH, crash/cymbal/ride,
    clap, tom, cowbell, rim, shaker, then bass, piano, strings/pad, organ, flute, guitar, trumpet/brass, bell,
    chord, lead/synth/saw/square; "bass drum" is a kick, so drums come first). Else the sound: a short one (under
    half a second) that doesn't loop is a drum: crossing zero over 2,500 times a second is noise (a hat if under
    0.2 s, else a snare), over 700 a snare, under that a kick; a long noise is a crash; anything else is tuned:
    a bass if it's under 180 Hz, else a lead.
  - **The pitch:** the sample is read as the file stores it (MOD: 8-bit; XM: 8- or 16-bit, each value the change
    from the one before), and played as the tracker would: ProTracker's C-2 (our C-4) at 8,287 samples a second,
    XM's C-4 at 8,363 moved by the sample's relative note and finetune (MOD finetune too, now read). The cycle
    length is found the "YIN" way (how unlike itself the sound is that many samples on) on the loop, or the
    middle of a long sample; Shift = the semitones between that pitch and the note's.
  - **toSong(module, picked, choices)** uses the choices (a note without an instrument number goes with the
    channel's last instrument). Without choices it's stage 1 as before (the band files still the same).
  - **Checked:** check_import.py's fourth check: a .mod with 7 samples made with known sounds (square waves 32, 64
    and 128 samples a cycle, noise, a 60 Hz thump, and names "Snare 2", "BassDrum", "slap bass") and an .xm with
    a 16-bit sample (a square 50 samples a cycle): every guess as written (lead 0, bass -24, hat, kick, snare,
    kick, bass -12; bass -8 at 167.3 Hz), and the notes imported with them (drums on C-4, the others moved).
    Headless (muted): the band's manic_miner.xm, the test files and these two go through both steps; every ▶
    works; each imported song plays; Undo; no errors.
  - Docs: the page's Help, tracker/README.md.
- **Where the micro:bit's space goes; patterns kept packed (13 Dec).** Kuro: "there's so little space for the
  tunes on the miucrobits - remind me where all our storage is going?", then "ok ram we're not ok on now i reread
  your message - now i'm frustrated by both", "yes do both, packed patterns first".
  - **Files (flash):** 512 KB, but MicroPython v2.1.2 itself is 416 KB (the language, music, speech, radio,
    audio) and its file area is fixed at 20 KB when it's built (microbit-fs says 20,480). The player takes 13.4
    KB of it, so a song.bin gets about 6.5 KB. Building our own MicroPython for more isn't worth it.
  - **Memory (RAM):** about 54 KB free once the player is loaded. Before: Canon used 32 KB (sounds 14 KB,
    patterns unpacked at 20 bytes a row 9 KB, Python's own overheads the rest).
  - **The change:** `player/main.py` keeps song.bin as it is (`song_data`); a pattern is now [rows, where its
    cells start]. `read_row` unpacks one row (4 cells) into five 4-byte arrays just before it plays; a D effect
    starting a pattern partway steps over the rows before. `draw_sounds` walks the order list with read_row too.
    The sound is unchanged: check_tracker, all 13 songs the same, sample for sample.
  - **On the board** (quiet copies), memory used, before -> now: Canon 32,192 -> 26,144; Korobeiniki 29,504 ->
    24,384; Jingle Bells 31,536 -> 25,056; Deck the Halls 30,992 -> 25,232; Maoz Tzur 33,312 -> 25,904; the rest
    18-22 KB now. Played Canon right through with the speaker off: frames over 2.5 ms 63 (the old player, the
    same test: 82), long waits about the same (1,531 / 1,475): unpacking a row each row costs no time to notice.
  - **The page's meter** now counts sounds + song.bin + 7 KB (Python's overheads, measured: 6-8.3 KB across the
    11 songs), so it shows about what the board really uses. Fits up to 33 KB (has played), "might not fit" to
    40 KB.
  - **`.mpy` tried, and it's out:** mpy-cross 1.18 made `hello.mpy` (51 bytes); on the board it's in the file
    list, but `import hello` says "no module named 'hello'", and `sys.implementation` has no `mpy` entry: this
    MicroPython was built without loading `.mpy` files.
  - **Shortening names instead** (python-minifier 3.4, measured on main.py): 12.9 KB now (no comments, tabs);
    10.6 KB without renaming; 8.7 KB renaming local names; 6.9 KB renaming all. Asked Kuro which copies.
  - Kuro: "explain the sends and put thing - also if we do the short names, I assume we can have that generated
    locally for us if we need to map line numbers?"; told: keeping every line in place needs no map at all (a
    little less saved than squashing lines together). Kuro: "yep option a works - gives creatives more freadom
    but still allows devs to work with it": shorten only the tracker's copy (Send, .hex, Save player), lines kept.
  - `make_editor_copy.py`'s `shorten()`: our own names get one or two letters (the most used the shortest);
    Python's words and built-ins, module names (audio, display...), anything after a dot, names given by name
    in a call (wait=True) and LOOPS stay. Spaces it doesn't need come out; a line inside brackets loses its
    indent. Checked when made: the same tokens in the same order apart from the names, the same number of lines.
    tracker/board_player.js: 8,416 bytes (was 12,906). The python.microbit.org copy stays readable.
  - check_tracker.py plays every song with the shortened copy too: all 13 the same, sample for sample.
  - On the board: the shortened player loads Maoz Tzur with 27,968 bytes free (the readable one 27,456: short
    names save memory too) and Canon with 27,728; it played Maoz Tzur right through (speaker off), timings like
    the readable player's. The page's .hex holds it (main.py 8,576 bytes in the file system); with Korobeiniki
    on, 7,296 bytes are still free: songs get about 11.8 KB, was about 7.3.
  - Docs: single/README.md, tracker/README.md (to read or change the player, use single/player/), Save
    player's hover text, CLAUDE.md's layout.
- **"▶ Show me": a quick guide (13 Dec).** Kuro: "what would be really good is a little animated 'how to make
  a track' guide that shows making a new song, adding a basic drum beat and tune to a track, with what keys are
  pressed, as a quick intro guide". Chosen: a guide that drives the real page (so it can't go out of date), not a
  video; a GIF for the CCC handout can be recorded from it later. Kuro: "sounds good do it".
  - `tracker/tour.js`: first 15 steps (`STEPS`, each what it says and what it does), about 80 s. A new song, 32 rows;
    Track 4: kicks (Step 8, Z x4), snares between; Track 3: hats (Step 4, Z x8); listen; Track 1: the lead,
    E W Q W E E E (one note a beat: "Mary Had a Little Lamb"'s start, traditional) and 1 for a stop; listen.
    Each key shows big in the panel (with a press flash); clicked things glow orange. It presses real key events
    on the grid and clicks the real list, boxes and cells, so the page does exactly what it does for a person.
  - Pause/Carry on (Space), Next (cuts the current wait short), Stop (Esc). Your keys and clicks are held off
    while it runs (a see-through cover; trusted key presses stopped). Your song is kept aside: the page doesn't
    save the guide's song over it while it runs (`window.tourBusy` in scheduleSave). At the end: **Keep this
    song** (one Undo still brings yours back) or **Back to my song**; Stop goes back to yours.
  - Tested headless, muted: the whole guide runs (83 s), makes the song as planned (32 rows: kicks 0/8/16/24,
    snares 4/12/20/28, hats every 4 from row 2, E5 D5 C5 D5 E5 E5 E5 and === on 28); Keep then Undo gives back
    Korobeiniki; Stop after 6 s gives back Korobeiniki, and the browser still keeps Korobeiniki; no errors.
  - Help, tracker/README.md and CLAUDE.md's layout mention it.
  - Kuro: "brilliant - let's add adding another pattern so we can show how the order list works too". Five more
    steps (20 in all, about 2 minutes): **Copy pattern** (pattern 01, the same drums), a new tune on it
    (W W W, 1, E T T: D D D, stop, E G G, the lamb's next bit), the order list lit up and explained, position 00
    then **Repeat** (order 00 00 01), and **▶ Song** with the grid following it. Tested headless, muted: runs to
    the end (121 s); order 0 0 1; pattern 01's tune D5 D5 D5 === E5 G5 G5 ===, its drums the same as 00's;
    Keep/Undo and Stop still give back your song; no errors.
- **▶ for the song's instruments (13 Dec).** Kuro: "instruments: there needs to be a way to preview/play
  instruments in the tune (like there is for the sets of instruments)". Each instrument in the list now has a ▶,
  as in the sets, that plays it on the note the song uses it for most (C-4 if none yet), without picking it.
  Help and tracker/README.md say so. Tested headless (muted): every instrument has its ▶ and note (Korobeiniki:
  lead C-5, arpchord A-4, octbass A-2, drums C-4); it plays; no errors.
- **Winter songs (13 Dec).** Kuro: "I think I'll use this tracker and player as part of the week 6 2026
  course. Scratch for making winter scenes, plus microbits for winter songs. So let's add a few winter songs to
  our examples".
  - Out of copyright, the tunes only, arranged by us: **Jingle Bells** (Pierpont, 1857; C major, bpm 160: verse
    and chorus, sleigh bells as short noise on the drum track, a bell lead in the chorus), **Deck the Halls**
    (traditional Welsh; bpm 140: a saw lead, then a harmony a third below), **We Wish You a Merry Christmas**
    (traditional English; a waltz, 48-row patterns of 4 bars of 12, oom-pah-pah bass), **Carol of the Bells**
    (Leontovych's *Shchedryk*, 1914, Leontovych died 1921; G minor, 3/4, 48-row patterns: the bell figure over a
    falling bass G F Eb D, building up, a breakdown an octave up, a drop with arpeggio chords). Only the 1914
    tune: Wilhousky's English words and arrangement (1936) are still in copyright and not used.
  - Written with a one-off composing script (not kept: the songs are the master copies). Melodies checked bar by
    bar for length.
  - On the board (quiet test copies): free memory after loading Jingle Bells 22,496, Deck the Halls 23,040, We
    Wish You 28,320, Carol of the Bells 28,112 bytes. check_tracker: all the same.
  - Docs: single/README.md, tracker/README.md, CLAUDE.md's layout.
  - Kuro: "good but all xmas/xian - can we find a hannakah song and maybe something else not xian/xmas?". Two
    more, notes read by a small parser straight from the LilyPond scores in Wikipedia's articles (not from
    memory): **Maoz Tzur** (the traditional version; an old German folk tune; C major, bpm 132, 20 bars: a bell
    over arpeggio chords, then with a harmony a third below on the same bell, quieter) and **The Skaters' Waltz**
    (Waldteufel, 1882, Waltz 1's 16 bars; A major, 3/4, bpm 180, 48-row patterns: the lower line of the score as
    the tune, its upper notes in bars 12-15 as a harmony; second time a bell an octave up doubled by the lead).
    Hanukkah, O Hanukkah has no score there (and I Have a Little Dreidel, 1927, is still in copyright).
  - Maoz Tzur first ran out of memory on the board (9 instruments: a lead, a bell and a harmony each needing
    their own sounds). Now the bell plays both the tune and the harmony: memory used 33,312, free 20,720 bytes
    (Canon, the fullest before, 32,192 / 21,856). Played right through on the board with its speaker off
    (`speaker.off()`, 95 s): no errors. Skaters' Waltz: used 28,752, free 25,280.
    The page's meter estimates Maoz Tzur at 24.4 KB, over its 24 KB "fits" line: since it plays, the line
    is now 25 KB (`FITS` in tracker.js).
- **The board's buttons: A pauses, B stops or starts again (13 Dec).** Kuro, about a song sent from the tracker:
  "it stops when you press b but it also needs a way to start it again - hmm actually want pause too. OK A is
  play / pause, B when paused starts song from beginning."
  - In `player/main.py`: **A** while playing pauses (the pause sign, two bars; the speaker plays a silent frame
    over and over, so the song's state waits); **A** again carries on from the same place. **B** while paused
    starts again from the beginning. **B** while playing still stops (so B always makes it go quiet), and after a
    stop **A** or **B** plays it from the beginning. Buttons are read once a row while playing, every frame while
    paused. The timing stats start again after a pause (it isn't a late frame) and for each play.
    Stopped shows a square (`Image.SQUARE`), not the pause sign: Kuro, "pressing B shows the pause sign, but
    really it's stopped ... shold show the auqre stopped box instead".
  - The program no longer ends after a stop: it waits for a button. So `check_tracker.py`'s pretend micro:bit
    now has button A and Image(picture), and ends its run when the player first waits (its `time.sleep_ms`).
    The sound is unchanged: every song the same, sample for sample.
  - The player is 12,457 bytes on the board; the fullest example (Korobeiniki) takes 84% of the 20 KB of files.
  - **Canon ran out of memory** on Kuro's board ("line 240": `MemoryError ... allocating 1056 bytes` in
    `draw_noise`), with about 22 KB free. Measured with quiet test copies: the button code costs only ~550 bytes;
    the trouble was the free memory left in small gaps, with no single 1 KB piece for a noise. Fix:
    `draw_sounds` draws the noises (the biggest pieces) first, then the rest. Same sounds in the same order for
    the random numbers, so the sound is unchanged (check_tracker: every song the same). On the board, all five
    songs load: free after loading Canon 21,856, Korobeiniki 24,544, Neon Grid 26,976, Pixel Quest 30,864,
    Starfield 30,768 bytes.
  - The button texts changed to match: single/README.md, tracker/README.md, the page's Help and its messages
    after sending or saving a .hex. (CCC's Week 6 still says "B stops it": still true.)
- **Import .mod and .xm, stage 1: the music (13 Dec).** Kuro: "i think we need two stages - first we import the
  mod/xm file's tracks and patterns and sequences: then we sort out samples wave forms", then "yes start stage 1".
  - `tracker/import.js` reads ProTracker `.mod` (4, 6, 8... channels by its signature; 31 samples; notes from
    periods: ProTracker's C-2, period 428, plays a sample as fast as XM's C-4, so C-2 becomes C-4) and FastTracker
    `.xm` (version 0104, packed and unpacked cells, instruments with several samples picked by note). Old 15-sample
    mods and old .xm versions are refused with a message.
  - **Import…** shows what's in the file and ticks the 4 busiest channels (notes in the patterns the order list
    plays); at most 4 can be ticked. Then the song comes in (Undo brings back the old one) and a report lists
    what was left out.
  - **Volumes, as the original plays them:** our player starts every new note at 64 unless its cell says, but in
    a .mod/.xm a note with its instrument starts at the sample's own volume, an instrument alone sets it, and a
    note alone keeps the channel's volume. So those volumes are written into the cells (a note alone gets the
    last volume set on its channel in that pattern, unless a slide has made it unknown).
  - **Effects:** kept 0xy, Axy, Bxx, Cxx (up to 40), Dxx, ECx, EDx, Fxx (not F00: ProTracker's stop); 1xx 2xx 3xx
    kept for when the board plays slides; 5xy and 6xy keep their volume slide; the volume column's set volume and
    slides (as Axy, when the cell has no effect). The rest are left out and counted in the report. Key off is ===.
  - Instruments: each one the picked channels use, as a plain square wave named after it (one word); numbers kept
    if they fit in 01-99. Notes outside C-0 to B-7 moved an octave in. The header's Title and By boxes are a
    little narrower so the new button fits on one line at 1400 px.
  - **Checked:** `single/tools/check_import.py`: the band's six .xm files, channels 1-4, give exactly what
    `band_to_song.py` makes (13,312 cells; with the band's start-each-pattern-fresh rule applied to both); a test
    .mod (6 channels) and a test .xm (5 channels) made by the tool, every cell's result written out by hand (one
    of my expectations was wrong: a note alone kept a volume set four rows before, which is right). On the page
    (headless, muted): the box, the 4-at-most limit, importing the band's Manic Miner and both test files, the
    report, playing, Undo, a file that isn't a mod; the earlier page tests still pass.
- **Tracker polish and help (13 Dec).** Kuro: "seems like polish & help are pretty easy - i nearly included import
  too but there's the instrument mapping... - so 1 and 2 pls".
  - **Solo** (S) next to mute (M) on each track; with any track on solo only those play. Both now work while
    playing: the page makes the sound again with the new mix and carries on from the same sample (it works out the
    moment to switch after making the sound, which takes ~20 ms; a first try worked it out before, and the
    music would have jumped back: the test caught it). A silent track's name is crossed out.
  - **Select a block:** Shift+arrows (or Page Up/Down, Home, End), dragging with the mouse, or Shift+click; Esc
    drops it, so does moving without Shift. **Ctrl+C / Ctrl+X / Ctrl+V** copy, cut and paste a block (with nothing
    selected, Ctrl+C copies the cursor's whole track, as before); **Delete** clears it.
  - **Transpose:** Ctrl+↑/↓ a semitone, Ctrl+Shift+↑/↓ an octave, on the block or the note at the cursor (heard
    when it's one note). Refused, with the count, if any note would go past C-0 or B-7. `===` is left alone.
  - The drawn-wave editor was already there (wave "drawn": draw on the canvas, choose 2-32 points).
  - **Help:** a **? Help** button opens a guide: what a tracker is, rows and time, tracks, a cell, notes, patterns
    and the order list, instruments, effects, select/copy/transpose, examples, the micro:bit. Buttons to hear
    notes (C-3, C-4, C#4, C-5, a scale), 4 tracks together, and each effect that has a sound (arpeggio, volume
    slide, volume, cut, delay, speed: little songs of their own, played by the page's player); the effects table
    under Keys and effects has the same ▶ buttons. Hover help added where it was missing (title, by, rows, wave,
    sets, the tracks). The example library was already done (the Examples menu).
  - Checked (headless, muted): selecting, copy and paste (cell for cell), transpose up and back and undo, the
    out-of-range refusal, cut and delete with undo, dragging, solo while playing (same point, within 0.1 ms),
    Help with all 12 hear-it buttons; the earlier page test still passes; no errors in the page.
- **No amps or speakers (13 Dec).** Kuro: "no we are not doing amps and speakers". The hardware step (a powered
  speaker or amplifier on pin 0) is off the plan; the built-in speaker is what we have.
- **A clip-on speaker after all (13 Dec).** Kuro: "the tunes feel quiet on the microbits, compared to when
  they're just playing a single note in band mode". Why: in the band one note gets the speaker's whole swing (and
  a band has 4-8 speakers); here four voices share it, so each gets a quarter (`LOUDEST = 31`), and the speaker
  is already at its limit (the 12 Dec loudness test). Kuro: "ok sounds like i need a speaker", then "i have a BT
  speaker with aux 3.5mm jack in it - how do i clip this up and test it? And let's diagram this and include in
  our docs". No code change: `audio.play` sends the sound to pin 0 as well as the built-in speaker
  (MicroPython's default). The wiring: an aux cable, its plug's tip to pin 0 and its sleeve to GND (ring unused).
  New: `single/docs/speaker_wiring.svg` (checked by turning it into a PNG in headless Chrome) and the section
  "A louder speaker" in `single/README.md` (steps, volume down first, what to check if it's silent or buzzes).
  Tried with Kuro's Bluetooth speaker (13 Dec). Kuro: "it works - sound quality isn't great, bit hissy - but to
  be fair so it the song in the tracker - and its louder which is the important thing". The hiss is in the sound
  itself (8-bit samples at 7,812 a second, as the tracker copies exactly), not the wiring; a bigger speaker just
  lets you hear it.
- **The page puts the song on a micro:bit (12 Dec).** Kuro: "now we need a direct web download to microbit with
  the tune - for the creatives who just want to make music", then "hey the makecode website just pairs then
  downloads... can't we do that?" and "plus we need a download hex". So two buttons, at the right of the play row
  next to the meter:
  - **Send to micro:bit:** WebUSB (Chrome and Edge), as MakeCode and python.microbit.org do: the first press
    shows the browser's box to pick the board; after that each press sends straight on. Partial flashing: only
    the flash pages that changed are sent. A V1 is refused (the player needs the V2's speaker).
  - **Download .hex:** the same hex as a file, for any browser: copy it onto the MICROBIT drive.
  - The hex: MicroPython v2.1.2 for V2 (the one `C:\bin\microbit_flash.py` uses) with `main.py` (the player
    without comments, `board_player.js`) and `song.bin` in its file system. Built by **microbit-fs**; sent by
    **microbit-connection** (the micro:bit Educational Foundation's libraries, MIT, which python.microbit.org
    uses), bundled with esbuild into `tracker/lib/microbit_lib.js` (72 KB, one global `MicrobitLib`; still no
    modules, so the page works from disk). MicroPython's hex is `tracker/lib/micropython_hex.js` (1.2 MB), loaded
    only on the first send or download. Licences in `tracker/lib/LICENSES.txt`; rebuild steps in tracker/README.md.
  - Checked: the hex the page builds (headless Chrome, Korobeiniki) sets the same 467,236 bytes of flash as
    `microbit_flash.py main.py song.bin` makes on the PC, 0 different (compared by memory, not text: MicroPython's
    own hex uses old-style type 02 address lines, which microbit-fs rewrites as type 04). WebUSB is there on the
    page from disk too (Chrome counts file:// as secure).
  - **On a board (13 Dec):** Kuro tried the buttons on the live page: "that works!"
  - The CCC course (Blocks to Python, Week 6, its students page and helper guide) now links the live tracker.
- **Page tests muted (12 Dec).** Kuro: "why does every thing i ask you make some loud sound on my pc?" Headless
  Chrome still plays out loud: every page test was playing the examples through his speakers. All test scripts
  now start Chrome with `--mute-audio`; CLAUDE.md says so.
- **The page opens with Korobeiniki (12 Dec).** Kuro: "page should default to koreobeki example bing loaded". On a
  first visit (nothing kept in the browser) `load()` in `tracker.js` opens the Korobeiniki example instead of an
  empty song; a song kept from an earlier visit still comes back, and **New** still starts empty. Headless Chrome
  with a fresh profile: Korobeiniki loaded (song.bin 4,503 bytes), the rest of the page test passed, no errors.
  Then Kuro: "https://mtg101.github.io/Techno-bit/tracker/ is empty tune": his browser had kept the empty song from
  his first visit, and a kept song came back first. Now a kept song comes back only if something is written in it
  (`hasCells`); an empty one gives way to Korobeiniki. Tested headless: fresh, Korobeiniki; empty song kept,
  Korobeiniki; a song with one note kept, that song.
- **The tracker on GitHub Pages (12 Dec).** Kuro: "yes put it on github pages". Pages switched on for the repo,
  served from `main`, `/`, with an empty `.nojekyll` so GitHub serves the files as they are (no Jekyll build: our
  docs could trip it, and the page needs none). The tracker: https://mtg101.github.io/Techno-bit/tracker/ (the site's root has no page
  of its own). Built in about 30 s; the page and `examples.js` answer 200; headless Chrome on the live page opened
  Korobeiniki from `?example=0`, played it and followed it. Every push to `main` updates it.
- **The examples: all 64-row old-school tracks (12 Dec).** Kuro: "example: demo frere jaque - don't need that - and
  let's remake the canon and koriotetris into proper 64 row veersions".
  - Frère Jacques and the band's 32-row Korobeiniki and Canon moved to `_to_delete/single_songs/`.
  - **Korobeiniki** (A minor, bpm 150, 58 s): the tune's notes from the band's track 1 (a band row, an eighth, is
    2 rows here), arranged: an intro of arpeggio stabs (cut with `EC1`), the A tune (Am Am E Am, Dm C E Am), the A
    tune again an octave up with an octave flutter (`0C0`), the slow B tune with fades (`A01`), round again. Lead
    (square 50), arpeggio chords (square 25, duty envelope), octave bass, drums on one channel, snare fills.
  - **Canon** (D major, bpm 150, 58 s): Pachelbel's ground (a chord every half bar) with arpeggio chords and an
    octave bass; the variations from the band's track 1 played as a real canon: each new one on track 1 while the
    last moves to track 2 (V1, V2 over V1, V3 over V2, V4 over V3, V3 up an octave over V4), a breakdown.
  - Both mostly square waves, so loud: rms 40 and 43 at `LOUDEST` 31. Memory 21.1 and 22.7 KB (fit).
  - Examples menu: Korobeiniki first; no "Demo" label. `check_tracker.py` same bytes and samples on all;
    each example opens and plays in the page.
- **Committed and pushed** (Kuro: "just commit and sync for now"): Techno:bit `50c1083`, breadboard
  `6b18c79`. Both repos' GitHub security protections checked: all the free ones on.
- **Extras for the single version: visual effects** (Kuro: "if it's hooked up to OLED or LED strips, we can use
  those for fx - add to the plan"). Added to `PLAN.md` after the later phases: ideas for strips and the OLED,
  and what to find out first. Strips pause everything briefly (~0.25 ms for 8 LEDs); a whole OLED screen over
  I2C takes tens of ms, far longer than the 4 ms between sound frames, so it would go a bit at a time. The OLED
  needs pins 19/20 (the breadboard's I2C gotcha) and 1 KB of memory. The sound comes first.

**More web tracker ideas (11 Dec).** Kuro: "presets of instruments (basic drum kits, different melody notes
(trumpet, piano, guitar - even if they're not very like it)", "help: trackers explained, hover help, tracker
notes and FX explained, library of example tunes (public domain and/or ai generated)", "import pro/wm mods
(tracks basically work apart from FX, samples will need mapping to waveform instruments: web app can play samples
and let use pick waveworm instrument to replace it)". Added to `PLAN.md`: presets in phase 4 (Instruments); new
phases 7 (Help) and 8 (Import `.mod` and `.xm`; "pro/wm" = ProTracker/FastTracker, Kuro: "yes that's
correct"). The preset lists are examples, not the full set (Kuro: "add 'etc' as we'll want more than just 4
types of drum and 3 types of instrument"). Noted: the
example library follows the band's copyright rule; imports may have more than 4 channels (pick 4); effects we
don't have are dropped with a list; `band/tools/xm.py` already reads `.xm`.

**Earlier (8 Dec):**

**Board tests done, Arirang dropped, NeoPixels added to the plan (8 Dec).** Kuro: "we don't need Arirang any
more - take that off the plan", "I've tested on the board all good", and a new idea: "using WS2812 / WS2812B
("NeoPixel") strips. eg each microbit gets a strip of 8 leds, and it acts like a tracker showing notes falling
down, with different colours for different instruments. Or each strip could visualise in different ways."
- `mods/arirang.xm` moved into `_to_delete/` (it's in git); the tools' usage examples now say `my_tune`
  instead of `arirang`. Arirang added to CLAUDE.md's "tried and dropped" list.
- `PLAN.md`: the board tests ticked (the 8-track Canon and Ode, Midnight Diner's second bass, Manic Miner's
  noise, sound balance, radio band 24). Then, Kuro: "don't need done lately, or the student laptop check" -
  both taken out of the plan (the history stays here). Next:
  1. the tune-making app/script, 2. NeoPixel strips (ideas and things to find out first: hardware and power,
  the pin - P0 also carries the sound on a V2 - Blocks, timing, boards without a strip).

**Earlier (3 Dec):**

**The programs have their own folder (3 Dec).** Kuro: "let's put the .py files in their own folder". The six
programs moved (with `git mv`, so git shows renames) into `programs/`. `tools/xm_to_program.py` now takes its
tracker code from `programs/korobeiniki.py` by default and writes `programs/<tune>.py` unless given `--out`. Docs
updated (README, CLAUDE.md, PLAN.md, tools/README.md, the tracker format doc, the tools' usage lines). Checked:
all six `.xm` still rebuild byte for byte (Korobeiniki through the new default output, in place: no change), all
six pass the pretend micro:bit, the tools work from inside `tools/` too, all doc links work.

**What's next is now in `PLAN.md`** (3 Dec, first Claude Code session in VS Code). Claude Code read the docs and
checked the tools on Kuro's PC: all six `.xm` files rebuild into exactly the live programs, all six pass the
pretend micro:bit, and `mods/arirang.xm` passes `check_tune.py` (no warnings) and the whole pipeline. Kuro:
"I can't remember if I checked arirang (it's been a few weeks)... we probably need a plan.md or something for
what's next?" There's no record of a listen, so that's step 1 of the plan. Also: a `.gitignore` for `_to_delete/`
(so Stage All never commits it; the folder itself isn't there now), and the old "To do" list replaced by a pointer
to `PLAN.md`.

**Earlier (3 Dec 08:45):**

**No more planning stage (3 Dec 08:41).** Kuro: "having worked on other projects with Claude, I understand more
how it works, trust it more, plus you know version control. So I don't need this planning stage or folder any more.
Move any planning mods to main mods and put notes somewhere else - and update all our docs so we're no longer
using planning/promote". Done:
- `planning/mods/arirang.xm` -> `mods/arirang.xm` (unchanged); `planning/NOTES.md` -> `NOTES.md` (top level, next
  to `CLAUDE.md`); the empty `planning/` (and `planning/tools`) moved into `_to_delete/` for Kuro to delete.
- `CLAUDE.md`: "How we work" rewritten - work directly in the project, explain as you go, check before handing
  over, Kuro reviews and commits, never delete (use `_to_delete/`), keep NOTES.md current.
- `README.md`: the `planning/` row is now "CLAUDE.md, NOTES.md - behind the scenes"; the AI-use section says Claude
  works directly and Kuro reviews, tests and commits. `tools/` examples use `mods/arirang.xm`.
- **Now:** live = six tunes + `tools/` + `CLAUDE.md`; in progress = Arirang (`mods/arirang.xm`, not yet in the
  README: needs Kuro's listen, its program, a MakeCode project and hex). Next: move to Claude Code in VS Code.

**Earlier (5 Nov 18:05):**

**Live: six tunes**, one program each, all 8 tracks: `korobeiniki.py`, `canon.py`, `ode_to_joy.py`,
`midnight_diner.py`, `manic_miner.py`, `major_general.py` (the same tracker code, notes C-3 to B-6;
`manic_miner.py` adds three noise sounds for its tape loading). Their `mods/*.xm`, `hex/microbit-TB-*.hex` (MakeCode's download names), `docs/tracker_format.md`, the
front page `README.md` (= the guide, with "How to play") and `media/`. Controls: A = track, logo = conductor,
B = play/stop.

**Promoted 5 Nov 01:32** ("let's promote everything"): Manic Miner - `manic_miner.py`, `mods/manic_miner.xm`,
`README.md` (five tunes, its row with hex and MakeCode link), `docs/tracker_format.md` (extra sounds a tune can
bring, the noise waves, LEDs, XM instrument 11, its pattern table). Each matched its draft; all links work.

**PROMOTED 3 Dec 08:37** ("promote"): `CLAUDE.md`, `tools/` (5 files) and `README.md`; each matched its draft,
all links work, `tools/check_tune.py` and `tools/mock_microbit.py` run from the top level. **New rule (Kuro,
08:38): "don't delete files - just move to a 'to delete' folder that I will manually delete"** - so Claude never
deletes: it moves things into `_to_delete/` (added to CLAUDE.md). The empty `planning/tools` folder is in
`_to_delete/planning_tools`.

**Claude Code handover - CLAUDE.md and the tools (drafted 3 Dec).** Kuro: "on other projects Claude Code inside
VS Code is even more useful - write a claude.md for this project", then "can you put those tools in the repo before
I switch over?". Drafts in `planning/`:
- `CLAUDE.md` - the notes for Claude Code: the project, how we work, code rules, the tracker format, the checks,
  the tunes and sources, where things stand. Promoted, it sits at the top level as `CLAUDE.md` (Claude couldn't
  write into `.claude/`; Kuro can move it to `.claude/CLAUDE.md` to keep the top level tidier).
- `tools/` - **rebuilt** (the originals were in the chat's temporary workspace, cleared during the November-December
  pause), plain Python 3, nothing to install: `xm.py` (read/write `.xm`; instruments copied from a template tune),
  `check_tune.py` (the rules: problems vs warnings - rubs, doubled drums, back-to-back repeats, unused patterns),
  `xm_to_program.py` (`.xm` -> program, tracker code from a base program, default `korobeiniki.py`; refuses sounds
  or notes the base can't play), `mock_microbit.py` (runs a program on a pretend micro:bit and checks it against its
  `.xm`), `README.md` (how to use them). **Checked (in the cloud and on Kuro's PC):** every live `.xm` rebuilds
  into exactly the live program, byte for byte; every live program passes the pretend micro:bit; Arirang goes
  through the whole pipeline cleanly; the README's example works from a fresh folder. The one-off generator
  scripts for each tune were not rebuilt: the `.xm` files are the master copies. `check_tune.py` warns about some
  back-to-back repeats in the older tunes (mostly chugging bass; three in Midnight Diner's melody) and their known
  passing-note rubs: all played and accepted, so left alone.
- `README.md` - one new row in "What's in this project": `tools/`.

**Pending (5 Nov 19:35):** `planning/mods/arirang.xm` - song 7, Arirang K-pop style: to listen to (see "Song 7"
below). Then: an app/script to automate tune-making (Kuro, 19:18: "one more song before we make an app/script").

**PROMOTED 5 Nov 18:05** ("hex files updated - let's update docs and promote everything"): all six programs,
all six XMs, `README.md` (the rewrite + six tunes + the G&S credit) and `docs/tracker_format.md`; each matched its
draft, all links work, drafts removed. Hexes: all six re-downloaded by Kuro (17:52-17:59), including the new
`hex/microbit-TB-Major-General.hex`. **Still to come:** the G&S Archive MIDI (`pp13.mid`) as a reference copy. (The
Major-General's MakeCode link was added to the README 18:01.)

**The bass octave for every tune, and song 6** (drafted 18:05, now live): Kuro: "that sounds ok with the extra
octave lower available. Let's let all the songs do that - and make the code for all of them in suggestions along
with their new xms". Drafts in `planning/`:
- **The tracker code (all six programs):** the note table (`create_tones`: `note_names` / `note_hz`) now starts at
  **C-3** (131 Hz) instead of C-4: 48 notes, C-3 to B-6. Nothing else in the code changes (checked by AST against
  the live programs: only `create_tones` differs). The LEDs still work: they use the note's index modulo 12.
- **The five tunes' XMs** (`planning/mods/*.xm`): **track 2 (the bass) an octave lower**, nothing else changed
  (checked: every other track byte-identical in its cells, track 2 exactly 12 notes down, same order). Track 5 is
  unchanged, so where it doubled the bass it now doubles it an octave up (the Major-General's trick). Track 2
  ranges now: Korobeiniki C-3 to A-4, Canon D-3 to D-5, Ode C#3 to B-4, Midnight Diner C-3 to B-3, Manic Miner
  F#3 to A-4. No new rubs (an octave can't add any; the few passing-note rubs in Korobeiniki, the Canon and Ode
  were already in the originals).
- **The six programs** (`planning/*.py`): built from those XMs with the new tracker code (`manic_miner.py` with
  its noise sounds); `major_general.py` is new. On the mock micro:bit: every array matches its XM, every track
  plays the XM's sounds, every tone finds its frequency (lowest 131 Hz); no non-block Python.
- **Docs:** `planning/README.md` (the rewrite from 02:15, plus: a Major-General row - hex and MakeCode "to come" -
  and the credit to the G&S Archive, CC BY-SA 4.0; notes C-3 to B-6; six programs) and
  `planning/docs/tracker_format.md` (48 notes, an octave 3 column, "Octave 3, the bass octave", six programs, the
  Major-General's pattern table).
- **Tried on the boards** (5 Nov 17:46): "that range is better - even on devices it sort of works".
- **Next:** Kuro listens / tests on the boards; makes MakeCode projects - the five existing ones updated (paste
  the new program into each) and a new one for the Major-General - and the hexes; then we promote.
- (A tool bug found on the way, fixed: Claude's XM reader still had the abandoned Spectrum-loading instruments as
  instrument 11; it is back to Manic Miner's noise sounds.)

**Promoted 5 Nov 18:05 (drafted 02:15):** `README.md`, a rewrite of the front page as a proper README ("the readme has
got clunky - 'about this project' starts 'plus i think' - fix it all to be a proper readme"): new "What you need";
"What it is" folded into the intro and "How it works"; "About this project" rewritten from Kuro's own words;
same facts, links and sections otherwise. To read and agree, then promote.

**Before that, nothing pending** (5 Nov 02:05): `planning/` holds only these notes, so everything is in step. Kuro: "we are
good with our 5 tunes as they are". The song 5 candidates (Mountain King, Drunken Sailor) were dropped - their XMs
deleted from `planning/mods/` (they are in git at `b337ad6`) - and the more Spectrum-like Manic Miner loading was
abandoned (see below).

**MakeCode projects** (made by Kuro; all in the README):
Korobeiniki https://makecode.microbit.org/S54592-76373-74001-91871 ,
Canon https://makecode.microbit.org/S16435-66036-39782-77562 ,
Ode to Joy https://makecode.microbit.org/S92579-43021-82836-81182 ,
Midnight Diner https://makecode.microbit.org/S89025-71001-08778-34052 ,
Manic Miner https://makecode.microbit.org/S46227-98521-34187-17442 ,
The Modern Major-General https://makecode.microbit.org/S48230-90942-42245-11074 (5 Nov 18:01).
(The original all-in-one project https://makecode.microbit.org/S26000-11508-29408-02742 is mentioned as history.)

**Not yet tested on the real boards** (checked only on the mock micro:bit):
1. The 8-track Canon and Ode to Joy, Midnight Diner (is the second bass loud enough?) and Manic Miner (does the
   noise loading - the noise wave with a warble - sound like a Spectrum on the real speaker?).
2. MakeCode on a student laptop: is Blocks fast enough? (About 4,000 blocks per tune.)
3. The boards: 4 boards, 8 + a conductor, B on a single track.
Each song's hex has about 111 KB free (measured 4 Nov; Manic Miner's is a little smaller).

**Docs check (5 Nov 01:35, after promoting Manic Miner):** README and `docs/tracker_format.md` read against the
five programs: pattern counts and song lengths (16/64 x3, Midnight Diner 19/28, Manic Miner 14/28), the Korobeiniki
example bar, every LED position and brightness (`bright_dim` 128, `bright_wait` 30), radio group 23 / band 24 /
power 7, the messages, the file list, links - all correct. Four small fixes drafted in `planning/`: the README's
A-button track list is Korobeiniki's (now says so); "row 7 is the 7th entry" (it's the eighth: arrays count from
0); tracks 5-8 "only add drums and bass" (Manic Miner's loading adds noise there too); "no effects" (cells have
none, but the noise sounds' recipe uses a warble).

**Next after that:** making tunes from `.xm` files - the converter and its rules doc (draft in git at
`f50c8f5`, needs the new names; no template needed: any song's program and `.xm` serve as one). Later a web page.

**Parked:** sending radio numbers twice / counting misses / logging; compiling on the PC with MakeCode's own
command-line compiler; sound balance; more tempos and instruments.

**How we work:** see "How we work" below.

---

## How we work (agreed 4 Nov; changed 3 Dec)

**Since 3 Dec 2026** (see `CLAUDE.md` for the full version): Claude works directly in the project, explains every
change, and checks it with the tools; Kuro reviews, tests on the boards and commits (Stage All). Claude doesn't
commit or push unless asked, and **never deletes**: it moves things into `_to_delete/` for Kuro. No `old/`
folders - git keeps the history.

**Before 3 Dec** every change was drafted in `planning/` (mirroring the project) and "promoted" when agreed; the
Decisions below refer to that.

**Code rules:**
- **Go slowly.** One small step at a time, explained well enough to repeat to the coding club. No big code
  drops without a go-ahead.
- All Python must be **block compatible**: paste into MakeCode, flip to Blocks, and it should render as real
  blocks, with no grey `<python code>` blocks hiding logic. Avoid Python string methods such as `.split()`,
  `.find()`, `.strip()`: MakeCode turns them into hidden helpers with no block. Use the text blocks instead:
  `substr`, `index_of`, `char_at`, `includes`.
- **MakeCode is the source of truth for the block layout.** The `.py` files in GitHub are copies for version
  control; MakeCode writes functions in its own order when it exports Python, so when a program comes back from
  MakeCode, Claude compares it by what it does (functions, arrays), not by its text.

---

## Where things are (3 Dec 08:45)

```
README.md                         the front page and guide (merged 4 Nov 23:15; docs/guide.md folded into it)
programs/ korobeiniki.py canon.py ode_to_joy.py midnight_diner.py manic_miner.py major_general.py   one per song
          (at the top level until 3 Dec 2026)
mods/   korobeiniki.xm canon.xm ode_to_joy.xm midnight_diner.xm manic_miner.xm major_general.xm   (all 8 channels)
hex/    microbit-TB-Korobeiniki-Tetris.hex microbit-TB-canon.hex microbit-TB-ode_to_joy.hex
        microbit-TB-midnight-diner.hex microbit-TB-Manic-Miner.hex microbit-TB-Major-General.hex
docs/   tracker_format.md
media/  technobit-demo.mp4
tools/  xm.py check_tune.py xm_to_program.py mock_microbit.py README.md
CLAUDE.md NOTES.md                instructions for Claude Code; these notes
_to_delete/                       not part of the project: for Kuro to delete
```
(Until 4 Nov 23:10 the students' files were in a `techno-bit/` folder; NOTES entries before then use those paths.)

**Promoted 4 Nov 17:10** (agreed: "just docs and we agreed it's good"): `README.md` (the front page),
`techno-bit/docs/guide.md` (for students), `techno-bit/docs/tracker_format.md` (the newest format doc). All links
checked (one fixed: the video is at `techno-bit/media/`). Nothing pending in `planning/` now.
**Promoted 4 Nov 17:20:** a fuller front page `README.md` (title, "What it is", "How it works (the techie bit)",
"Try it", and a rewritten "AI use" saying honestly who does what). (A VS Code README in `techno-bit/tools/local_build/`
was promoted too, then deleted with that folder the same day.) Every line of the old front page is now in one of the
READMEs. Nothing pending in `planning/`.

**Pending (in `planning/`, to TEST before promoting):** one program per song (agreed 4 Nov 17:34):
- `techno-bit/korobeiniki.py` (8 tracks, 92 KB), `techno-bit/canon.py` (56 KB), `techno-bit/ode_to_joy.py`
  (55 KB) - replace `techno-bit/main.py` (195 KB, all three).
- `techno-bit/docs/guide.md`, `techno-bit/docs/tracker_format.md`, `README.md` (front page) updated to match.
- Then: one MakeCode project per tune, hexes saved as `techno-bit/hex/<tune>.hex`; `main.py` and
  `hex/techno-bit.hex` go.

**The first one-song attempt + the XM converter** were deleted from `planning/single_song_paused/`
(4 Nov 17:42); they're in git at commit `f50c8f5` ("more refactors..."), path
`planning/single_song_paused/techno-bit/`. For the XM step, get back `tools/xm_to_makecode.py` and
`docs/making_tunes.md` from there (`git show f50c8f5:planning/single_song_paused/techno-bit/tools/xm_to_makecode.py`);
they use the older `lead_00` names and need updating to `track1_p00`.

## Decisions

### The tracker format (see `microbit_tracker_format.md` in the project root)
- Cells: `tone D-6` (pitched note), `wave kick` (sound), `x` (silence), `-` (rest: carry on, do nothing).
- Note names are 3 characters: letter, `-` or `#`, octave (`C-4`, `C#4`). Sharps only. A name is looked up in
  `note_names` and the Hz value read from the same position in `note_hz`. 36 notes, C-4 to B-6; a name outside
  that range is not found and plays nothing.
- Because every tone cell has the same layout (`tone D-6`: positions 0-3 `tone`, 4 a space, 5-7 the note name),
  `play_note` reads it with **substring** blocks: `substr(0, 4)` is the kind, `substr(5, 3)` is the note name.
- 12 wave names: kick, snare, clap, hat, openhat, crash, tom_lo, tom_hi, pew_lo, pew_hi, hoover_e, hoover_a.
- One row = an eighth note = 200 ms (150 BPM). A pattern = 32 rows = 4 bars.
- One array entry per cell, one array per pattern, plus an order list. No volume, no effects.

### The tune and the boards
- Tune: `mods/korobeiniki_techno_4ch_microbit.xm` (4 channels, 16 patterns, 64-slot order list, 10 instruments).

### Song 2: Canon in D, bhangra techno
- Tune: `mods/canon_bhangra_4ch_microbit.xm`; generator `planning/make_canon_xm_microbit.py`.
- Why Pachelbel: the Knight Rider theme is under copyright (other people's versions don't change that), so the
  second tune had to be public domain. Pachelbel's *Canon and Gigue in D* (about 1700) suits 4-bar techno: an
  8-chord loop over an 8-note ground bass.
- Same setup and the **same 10 instruments, byte for byte**, so the code, LEDs and converter work for both songs.
- The 8 chords (D A Bm F#m G D G A) are stretched to 2 per bar: one pass of the ground bass = one pattern.
  Bass lifted to D5-D4 so it keeps its shape above the speaker's floor.
- Lead lines V1-V3 are Pachelbel's violin lines; V4 is new. In the canon patterns (V2-V4) track 3 plays the
  line track 1 played one pattern earlier: a real canon across two micro:bits.
- Bhangra: dhol groove on the toms (low tom = deep head, high tom = sharp head) with claps on beats 2 and 4,
  over a four-on-the-floor kick. Hoover stabs: A-4, except E-4 over the A chord.
- Patterns: INT1 INT2 V1 V2 V3 V4 D1 D2 D1x D2x BR1 BR2 BU1 BU2 RLD OUT (letters A-P in the same order).

### Tried for song 3: Bella Ciao, chiptune techno
- Tune: `mods/bella_ciao_techno_4ch_microbit.xm`; generator `planning/make_bella_ciao_xm_microbit.py`.
- Traditional Italian folk song: only the traditional melody, no lyrics, no modern arrangement.
- Melody checked against 8notes.com's violin MIDI (fetched once through the built-in browser): the 8-bar verse
  matches note for note and every note is on the eighth-note grid, so nothing is rounded.
- Moved to A minor so the Hoover's two pitches (A, E) are the key note and its fifth. Lead E5-F6 (loud on the
  speaker). Chords per half bar: Am x7, A7 | A7, Dm, Dm, Am, Am, E7, E7, Am.
- Same setup and the same 10 instruments, byte for byte. Pattern names and the 64-slot song order follow
  Korobeiniki's; B1/B2 are the "bella ciao, bella ciao, bella ciao ciao ciao" hook chopped and looped.
- **Synthwave version** (`mods/bella_ciao_synthwave_4ch_microbit.xm`, generator
  `make_bella_ciao_synthwave_xm_microbit.py`): the techno version sounded too much like Korobeiniki, so this one
  changes the groove, not just the tune. Felt at half speed (75 BPM, one row = a 16th): half-time drums with a
  big snare on 2 and 4 and tom fills, a steady 16th-note bass, a two-octave arpeggio running on track 3 with
  Hoover hits in the choruses, the melody stretched to half speed (an octave lower in the verses). No acid
  octave pump, no pew-pews. Patterns: INT1 INT2 V1-V4 C1-C4 HK BR1 BR2 BU1 BU2 OUT.
- Bella Ciao's melody felt too weak in synthwave, so we moved on to Ode to Joy (below).
- Also tried: Dvorak's New World Symphony (XM in `mods`, not used: didn't work as techno). Ruled out as
  copyrighted: Knight Rider, West Side Story (until 2060), Midnight Diner's "Omoide".

### Song 3: Ode to Joy, drum-heavy synthwave (chosen 1 Nov)
- Beethoven's Symphony No. 9 (1824), public domain. Song `#`. The one to use:
  `mods/ode_to_joy_synthwave_v3_4ch_microbit.xm` (generator `make_ode_to_joy_synthwave_v3_xm_microbit.py`).
- How we got there:
  Three versions (removed from `mods` 4 Nov; in git history): `ode_to_joy_trance_4ch_microbit.xm`,
  `ode_to_joy_minor_4ch_microbit.xm`, `ode_to_joy_synthwave_4ch_microbit.xm` (one generator,
  `make_ode_to_joy_xm_microbit.py trance|minor|synthwave`). Same tune, chords, patterns and order; only the
  arrangement differs. Melody written from memory, not checked against a score.
  Chosen style: **synthwave**, made drum heavy (1 Nov): in the drops track 3 is a second kit (claps on
  the snares, tom grooves, crashes, a tom cascade at the end).
  Then syncopated (it sounded too regular, "like a recorder recital"): the melody re-rhythmed with the
  same notes in the same order (3+3+1+1 and 2+1+3+2 bars, phrase B anticipating the beat), the kick in a
  3+3+2 pattern with the snare on the half-time backbeat, offbeat claps and toms on track 3, the bass
  locked to the kick, and a gated verse arpeggio. Off-beat notes: melody 14% -> 38%, kick 12% -> 40%.
  Then **v2, "everything at once"** (still sounded plain): `ode_to_joy_synthwave_v2_4ch_microbit.xm`,
  generator `make_ode_to_joy_synthwave_v2_xm_microbit.py`. The v1 file is kept to compare.
    1. Richer chords, two a bar: A F#m E A D A A E (phrase A), E E Bm F#m E A D E (phrase B).
    2. Minor verses, major drops: intro, verses and breakdown in A minor (C# -> C; Am F E Dm G), drops in A major.
    3. Key change: the last drops (KA KA2 KB) go up a step to B major, with Hoover brass hits on each bar.
    4. Counter-melody: in the verses track 3 answers the lead at the end of each bar.
    5. Edits: D1/KA stutter their last note, D2 cuts everything but the lead for the last half bar,
       D4/KA2 end in a tom cascade, the build ends with a beat of silence.
  Patterns: INT1 INT2 P1-P4 D1-D4 KA KA2 KB BR BU OUT (breakdown and build are one pattern each now).
  Checked: no melody note on a chord change is outside the chord, track 3 never plays a semitone from the
  lead, every cell converts to our format, same 10 instruments byte for byte.
  Then **v3, more drums** (v2 was "weirdly minor then anthemy" - good - but wanted more drums):
  `ode_to_joy_synthwave_v3_4ch_microbit.xm`, generator `make_ode_to_joy_synthwave_v3_xm_microbit.py`.
  Still 4 tracks (the conductor stays the metronome: we're recreating 4-track trackers). A micro:bit plays
  one sound at a time, so the extra drums go in the gaps; every tone is exactly as in v2:
    A. the bass track plays a clap/hat in its rests (rows 2 and 5 of each bar, and row 7 in the verses);
    B. in the drops track 3's second kit plays on nearly every row;
    C. in the verses track 3 has a light hat/tom/clap groove in the first half of each bar, under the
       counter-melody.
  No track doubles the same drum another track plays on that row (except the tom cascade, on purpose).
  About 44% more drum hits over the whole song.

### The boards and the code
- Tracks follow the XM channels: **1 lead** (melody), **2 acid** (bass), **3 vox** (voice lane: tone phrases plus
  claps, crashes, toms, pews, Hoover stabs), **4 drums** (kick and hats). **5-8 = extras** (see "8 tracks").
  **0 = conductor** (metronome + radio).
- Everything on the display is one character: tracks `0`-`8`, songs `*` (Korobeiniki), `+` (Canon),
  `#` (Ode to Joy).
- **Songs only** (1 Nov): the pattern screen is gone (a third set of 16 pattern letters would have been
  confusing). Controls: A = next track, logo = conductor (0), B = choose a song; then A = next song, B = play;
  B again = stop. Receivers still play whatever pattern number arrives by radio, so the radio sync is
  unchanged. Removed: `pattern_names`, `show_pattern_name`, `num_patterns`, the logo's songs/patterns switch;
  `choosing_pattern` became `choosing_song`. Patterns are now known by number (0-47) in the docs.
- Three songs, one per tune, each 64 patterns (about 6 min 50 s).
- In the code each track has 48 patterns: Korobeiniki's 16 (`lead_int1` ...) at 0-15, the Canon's 16
  (`canon_lead_int1` ...) at 16-31, Ode to Joy's 16 (`ode_lead_int1` ...) at 32-47. Each song's order list
  (`song_1` ...) points at its own patterns.
- Sounds: one function per sound (`play_kick` ...), recipes from the old `Claude/code/microbit_instruments.py` (removed; in git history).
- LEDs: one LED at a time. Waves on rows 1-2, related sounds share an LED; the low/open one is at
  `bright_dim` = 128 (half), the other at 255. Tones on rows 4, 3, 2 by note (not octave). Track on row 0
  while playing (tracks 5-8: their partner's LED at half brightness).

### 8 tracks (1 Nov, agreed: v3, to test): `main_8_tracks_v3.py` + `korobeiniki_techno_8ch_v3_microbit.xm`
- Up to 8 boards plus the conductor. **The 4-track version must work on its own**: tracks 5-8 are extras that
  only ADD, and they are **drums and bass, not melody or chords**. The conductor stays the metronome (we're
  recreating 4-track trackers, and 8-track ones).
- Only Korobeiniki has its own tracks 5-8 (memory). In a 4-track song nobody is silent: **track 5 plays
  track 1, 6 plays 2, 7 plays 3, 8 plays 4** ("take away 4"). Done with the lists, not with logic:
  `patterns_bass2` etc. point at the Canon's and Ode to Joy's track 1-4 arrays (nothing copied).
- The 8-channel XM: channels 1-4 are byte for byte the 4-track tune (mute 5-8 in OpenMPT = the 4-track
  version). Every extra board plays in every pattern; the parts start small and grow, so the drops are
  still the biggest:
  - 5 `bass2`: a second bass line, only the chord's root / fifth / octave (C-4 up), short punchy notes: half
    notes in the intro, 3+3+2 in the verses, offbeats in the drops, a pump speeding up in the build.
  - 6 `kit2`: hats and snare: light hats on the beat early on, a soft pulse in the breakdown, claps speeding
    up with the build, a second kit in the drops, hats thinning out at the end.
  - 7 `perc`: toms and claps: pick-ups in the intro, a tom groove, tom runs in the fills, a heartbeat in the
    breakdown, toms speeding up in the build.
  - 8 `hits`: crashes, extra syncopated kicks, open hats, pews.
- Checked: no semitone clash between the extra bass and anything tonal; no drum doubled on two tracks on a row;
  tones C-4..B-6; the pre-drop silences stay silent; every extra pattern has something in it; on the mock
  micro:bit Korobeiniki's tracks 5-8 match the XM and the other songs' tracks 5-8 are tracks 1-4.
- 64 new arrays (256 in all). Estimated flash: about 165 KB of program (out of about 190 KB) - to be measured
  from a real hex.
- How we got here: v1 had harmony / arpeggio / Hoover extras, mostly in the drops ("works well musically"),
  but most extra boards had nothing to play early on - not great for students. v2 kept every board busy (with
  pads and arpeggios). v3 made the extras drums and bass ("a nice mix").

### Radio sync: "a message always interrupts" (in `main.py` since 1 Nov)
- The conductor broadcasts every pattern number; that is the point of the demo.
- History: the conductor waited 50 ms after each pattern so boards had finished before the next number arrived
  (a board ignored numbers while playing). That left a 50 ms hitch every pattern. 10 ms sometimes failed:
  in a 5-board simulation about 1 in 3 patterns were missed, matching what was heard on the real boards.
- Now: a pattern number is **always accepted** and **interrupts** whatever is playing (`new_pattern`). The
  conductor sends with **no wait**. During a radio song a board waits for the next number in a fast loop
  (`pause 1`), not in `forever` (which only runs every 20 ms). "end song" is sent **after** the last number.
- Simulated result: no missed patterns, no gap, boards 1-5 ms behind the conductor. Confirmed on the real
  boards: "keeps things running nicely without the wait".

### Song 4: Midnight Diner (4 Nov 23:30, draft: `planning/mods/midnight_diner.xm`, to listen to)
- The Midnight Diner opening theme "Omoide" (Tsunekichi Suzuki) is his reworking of the Irish air "Pretty Girl /
  Pretty Maid Milking Her Cow" ("Cailín Deas Crúite na mBó", 18th century, public domain; JASRAC lists the song
  as based on an Irish folk song). We use **only the traditional melody**; Suzuki's lyrics and arrangement are
  his. (Earlier, on 1 Nov, Omoide was ruled out as copyrighted: the traditional air is the way round that.)
- Melody: Ed Wosik's ABC transcription ("Pretty Maid Milking Her Cow", folktunefinder.com tune 17902), a waltz
  in E minor, A and B parts of 16 bars, a D-E-F# pick-up; played an octave up (D5-F#6). Two bars in the ABC were
  a beat short (A7 "E4D", B9 "d2 Bcd"): filled as E4 D2 and d2 B c d2. **Kuro to check by ear against the
  Omoide opening.**
- "Start traditional, add drums, speed up until it's techno": a waltz bar is squeezed into our bar as 3 + 3 + 2
  rows (beats on rows 0, 3, 6); the slow sections use 16-row bars (6 + 6 + 4).
  INT (arpeggio + bass, the pick-up), S1 (the tune, no drums), S2 (soft kick), S3 (+ hats), S4 (+ claps, tom
  pick-up) = the first 8 bars, slow; BU = full-speed build ending on the pick-up alone; A1-A4, B1-B4 = the whole
  A and B parts at full speed, four-on-the-floor; BR = breakdown, no drums; OUT = slow again, fading.
  Order: INT S1-S4 BU AA BB | BR S1 S2 BU A B A | BR S3 S4 BU AA BB | A S4 OUT (64 slots, 6.8 min).
- Chords (E minor) per bar: A = Em D D D G D Em Em Em D Em G C D Em Em; B = G G Em D C Bm Em Em G C D Em C D Em Em.
- 8 tracks: 1 melody, 2 bass (3+3+2 in the drops), 3 a guitar-like arpeggio (slow) / claps, pings and Hoover
  stabs (drops), 4 drums; 5-8 the usual drums-and-bass extras (add_8ch_extras.py, song "diner"), almost silent
  in the traditional opening (about 2 sounds a pattern), growing through S2-S4, full in the drops.
- Checked: the melody is the ABC note for note in every pattern; tones in range; no semitone rubs anywhere
  (tracks 2 and 3 pick another chord note if one would rub); no drum doubled; same 10 instruments; every extra
  pattern has sound; the pick-up into each drop plays alone.
- **First try rejected (4 Nov 23:31):** "not identifiable as the theme, too similar to the other tunes with the
  beepy backing; it needs to start slow, a single sound (shame it can't be a guitar), then gradually move to
  techno". Likely causes: the 3+3+2 squeeze bent the waltz rhythm; the usual backing from bar 1.
- **New plan:** keep it a **waltz all the way** - patterns don't have to line up with bars (12-row slow bars or
  6-row fast bars run on across patterns: 3 patterns = 8 slow or 16 fast bars). Open with the melody **alone**,
  plucked (notes cut about half way, like a picked string); then a bass note per bar; a soft kick on 1; the tune
  at double speed (same notes and rhythm); then **techno in 3** (a kick on every beat, hats between, claps), and
  the full 8 tracks. Boards 2-8 stay silent in the solo opening (on purpose here). The song may be shorter than
  64 patterns (about 4 minutes).
- **Step 1 now:** `planning/mods/midnight_diner.xm` is a **melody-only test** (replaced the first try): the A and B parts
  then A again, slow (one eighth = 2 rows), a straight waltz, plucked, nothing else; 12 patterns, 18 in the order,
  about 2 minutes; no pick-up at the start. If the melody isn't recognisably Omoide, the transcription is the
  wrong version and needs another source.
- **"It's 3/4... this isn't going to work, is it?"** Options: (1) techno in 3, (2) stretch each bar into 4/4
  (4+2+2), (3) a different tune. Kuro: "3 is probably the right answer but let's try 3/4 techno (option 1)".
- **Second try, waltz techno in 3** (4 Nov 23:40, `planning/mods/midnight_diner.xm`, to listen to): a waltz throughout,
  bars running on across patterns (slow 12-row bars, fast 6-row bars; 3 patterns = 8 slow / 16 fast bars):
  SO1-3 solo (the first 8 bars, slow, melody alone, plucked); JN1-3 joining (the next 8 bars, slow: + a held bass
  note each bar, a soft kick on 1 from bar 4, a hat from bar 6); WT1-3 waltz techno (the A part fast: kick on 1,
  "oom-pah-pah" stabs on beats 2 and 3, hats; the extras begin small); FB1-3 full techno in 3 (the B part: a kick
  on every beat, the bass pumping every row, a clap on beat 3, Hoover hits, all 8 tracks); FA1-3 the same with
  the A part and a roll at the end; OUT the last two bars slow and alone.
  Order: SO JN WT FB FA FB FA | SO WT FB FA | OUT = 34 patterns, 3.6 minutes.
  Bar 11's half-eighth F#-E turn is one F# at full speed. Tones held over a pattern boundary are struck again
  at row 0 (the micro:bit stops all sound at a pattern's end); the plucked lead just stops.
  Checked: the melody is the ABC note for note in every section; in range; no semitone rubs between any of the
  8 tracks; no drum doubled; the same 10 instruments; the solo really is the melody alone.
  Boards 2-8 are silent in the solo (on purpose, agreed), and 3-8 mostly in the joining section.
- **Third try, melody and beats** (4 Nov 23:45, `planning/mods/midnight_diner.xm`): "3/4 techno is cool! But I don't like
  the extra notes/tones, counterpoint to chords - stick to single melody plus drums, maybe a little chords".
  Now the only tones are the melody (track 1) and **one bass note a bar** (track 2); a **Hoover hit every 4 bars**
  in the full techno is the "little chord". Everything else is drums: waltz techno = kick on 1, "oom-pah-pah" on
  claps (beats 2 and 3), hats; full techno = a kick on every beat, snare on 2, clap on 3, hats; tracks 5-8 = toms,
  hats and snare, more toms, crashes and extra kicks. Checked: no rubs, no doubled drums, cells ok.
- **Fourth try, two basses** (4 Nov 23:50, `planning/mods/midnight_diner.xm`, to listen to): "bass I like - bass melody
  plus drums", then "maybe double bass - two types - as my micro:bits will struggle with bass: melody, bass
  rumble, bass notes, plus drums". Track 2 = **bass notes**, a smooth line (the chord's root on beats 1-2, its
  fifth on beat 3, no gaps; the whole bar in waltz techno). Track 5 = **bass rumble**, the same note low down,
  rolling between two octaves on every row in full techno, short notes on "pah pah" in waltz techno (its toms
  moved to track 7). Melody, bass notes, kick and hats unchanged. Checked: no rubs, no doubled drums, cells ok.
- **Fifth try, theme speed then the drop** (4 Nov 23:55, `planning/mods/midnight_diner.xm`, to listen to): "trying to start
  slow and speed up doesn't work - start at the normal theme tune speed, then ramp up some drums and drop into
  double time". The first half stays at **theme speed** (a 3/4 bar every 12 rows = 2.4 s, about 75 beats a
  minute): A alone (SO), A with the bass (JN), then B with the **drums building** (BU, 6 patterns, 4 bars a
  stage: kick; + claps and rumble; + hats and toms; + a snare roll getting faster, then 2 rows of silence).
  Then the **drop into double time** (6-row bars): FA FB FA FB FA, then the slow ending. The fast waltz section
  (WT) is gone. Order: SO JN BU FA FB FA FB FA OUT = 28 patterns, 3.0 minutes; 19 patterns in the file.
  Checked: no rubs, no doubled drums, cells ok.
- **Sixth try, less twiddly** (4 Nov 23:59, `planning/mods/midnight_diner.xm`, to listen to): "too much twiddly backing
  melody - makes it sound too similar to our previous tunes". In double time the rumble no longer rolls between
  octaves: it plays the bass's own note, low, as a short pulse on each beat with the kick (two boards on one note
  = a louder bass). The bass notes' fifth on beat 3 now goes below the root when it fits, so both basses stay in
  the bottom octave (nothing above B-4). Melody, drums and the build-up unchanged. Checked: no rubs, no doubled
  drums, cells ok.

### Song 5: Bella Ciao, Latin techno (5 Nov 00:40) - dropped 5 Nov 00:45
- Kuro: "Bella Ciao techno - but all Latin and not with the same techniques as the previous songs - still
  techno but needs to not just sound the same with a different melody". (Tried for song 3 as chiptune techno -
  too like Korobeiniki - and synthwave - the melody felt weak; see above.)
- Melody: the verse as checked for song 3 (8notes.com's violin MIDI, A minor, git `bb97906`); traditional, no lyrics.
- **Left out on purpose:** four-on-the-floor outside the drops, offbeat hats, the acid octave pump, the Hoover,
  pews, arpeggios, the snare-roll-and-silence build.
- **Latin instead:** the 3-2 son **clave** on claps (track 3; track 8 while track 3 plays horns); a **tumbao**
  bass (nothing on beat 1, the fifth on the "and" of 2, the next chord's root on beat 4 held over the bar line;
  track 2, track 5 doubles the hits); **congas** on toms (track 4) and **bongos** (track 7); the **cascara**
  (timbale-shell rhythm) on hats (track 6); **horns** - the hook a third below the tune (track 3); **coro**:
  call and response, the hook jumps from track 1 to track 3; a **descarga** percussion break with the horns'
  mambo stabs, ending in a timbale roll (abanico) into the drop; timbale "cha" and tom runs on track 8.
- Sections: INT1-2 percussion builds up (clave, congas, cascara, bass, bongos) | VA1-2 verse, no kick |
  VB1-2 verse, kick on 1 and 3, horns on the hook | D1-2 the drop: the verse, four on the floor | HK1 the hook,
  call and response | BR1-2 descarga | OUT1 the hook and a last hit.
  Order: INT VA VB D D HK HK VA BR D D HK HK OUT = 23 patterns, 2.5 minutes; 12 patterns in the file.
- Checked: no rubs, no doubled drums, tones in range, cells ok.
- **Second try, the tune from the start** (5 Nov 00:40): "when it gets going it's cool, but to start with I
  didn't recognise the theme - make the intro very clearly the Bella Ciao melody". INT1-2 now play the verse's
  first 4 bars ("una mattina... o bella ciao, bella ciao, bella ciao ciao ciao") twice: first over only the
  clave, then with congas, cascara, the tumbao bass and bongos coming in under it. Rest unchanged. Checked again.
- **Third try, half speed first** (5 Nov 00:45): "start at half speed for a few patterns, then double speed once we
  get going". The intro (now INT1-4) is the same music stretched to half speed (every row becomes two: tune,
  clave, congas, bass), ending in a full-speed snare roll into double time; it then goes straight to VB (the
  verse with a kick). Order: INT1-4 VB D D HK HK VA BR D D HK HK OUT = 23 patterns, 2.5 minutes; 14 patterns in
  the file. Checked again.
- **Dropped** (5 Nov 00:45): "that doesn't work as techno - reverse ferret and abandon all that"; Kuro chose to
  drop Bella Ciao entirely, not just the half-speed intro. (Liked on the way: the Latin drops "when it gets going
  it's cool".) The draft was never committed; Claude's generator was in the session scratchpad only. Bella Ciao has
  now been tried three ways (chiptune techno, synthwave, Latin techno).

### Song 5 candidates (5 Nov 01:10) - Manic Miner chosen; the others dropped 5 Nov 02:05 (XMs in git at `b337ad6`)
- Kuro: "everything I think of is copyrighted - from Red Dwarf to anything by the Chemical Brothers". Claude
  suggested out-of-copyright tunes (composer dead 70+ years, the UK rule; only the melody, never a later
  recording or arrangement): Mountain King, Bach's Toccata, Holst's Mars, Ravel's Bolero, Drunken Sailor, or an
  original. Kuro: "why not all of them! Create XMs first and I'll choose - and vary them, not just the same
  style with different melodies".
- **Not made:** Mars (5/4 with a triplet rhythm: triplets don't fit our fixed 200 ms rows) and Bolero (3/4 with
  triplet snare rolls - a second waltz after Midnight Diner - and Claude unsure of the melody note for note).
  Still possible later, as is an original tune.
- **All three melodies are from memory: check by ear.** All checked: no rubs, no doubled drums, tones in range,
  cells ok. Generators (Claude's scratchpad): a shared `tb_common.py` (samples, Section, writer, checks).
- **`mountain_king.xm` - stomping build** (Grieg, Peer Gynt, 1875; B minor, 1.6 minutes, 11 patterns). The riff
  starts on the BASS (track 2), plucked and alone, like Grieg's bassoons; it never drops, layers pile on. Grieg
  speeds up but our rows can't, so the drums speed up instead: a kick every bar (a timpani tom), then 1 and 3,
  every beat, then every row; then a snare on every row; a crashing end on B minor hits. Each section = the riff
  in B minor then F# minor (as Grieg). Order: S1 S2 S3 S3 S4 S4 S5 END.
- **`toccata.xm` - rave organ and breakbeat** (Bach, BWV 565, about 1704; D minor, 2.1 minutes, 7 patterns).
  Organ chords spread across boards (one note per board); the diminished chord piles up board by board
  (C# E G Bb) and resolves to D minor. Breakbeat drums (syncopated kick and snare, ghost snares), not four on the
  floor. Bach's opening on track 1, the "A-G-A" hook and the run down in the drops with a bass on the kicks and
  organ stabs; a fast figure in Bach's style (ours, not a quote: a held A against a falling line).
  Order: OPA OPB BK BK FG FG BK OPB FG BK BK END.
  - **Dropped** (5 Nov 01:10, "toccata doesn't work"): the draft deleted (never committed).
- **`drunken_sailor.xm` - robot electro** (traditional shanty; D Dorian, 2.5 minutes, 11 patterns). A drum
  machine: a skipping electro kick, the clap on 3 (half-time), straight 8th hats, laser zaps. Everything
  staccato: two rows per eighth note, one on and one off, so the repeated notes ("what shall we do") are heard
  separately (back-to-back rows of the same note run together on the micro:bit). The verse hands the tune
  between boards line by line (track 1, 3, 1, 3); in the chorus track 3 answers each note an octave up in the
  gap after it; a stutter breakdown (a machine-gun A); long smooth synth bass. Order: IN V C V C BR C OUT
  (V and C are 4 patterns each).
  - **Double time halfway** (5 Nov 01:05, "needs to go double time half way through"): after the stutter
    breakdown, FV and FC play the verse and chorus at full speed (one row per eighth, 2 patterns each). So the
    repeated notes don't run together, the tune **ping-pongs between tracks 1 and 3 note by note**, giving each
    board a gap. The clap moves from beat 3 to 2 and 4 (track 4). Order: IN V C BR | FV FC FV FC FC OUT =
    21 patterns, 2.2 minutes; 15 in the file. Checked: no rubs, no doubled drums, in range, cells ok.

- **`manic_miner.xm` - Spectrum game techno** (5 Nov 01:10; Kuro: "can we do the Manic Miner theme in techno").
  The Manic Miner in-game music (ZX Spectrum, 1983) is Grieg's Mountain King, so only Grieg's notes are used,
  nothing from the game (code, sounds or arrangement); the game-style touches are ours. Different from the
  stomping Mountain King: full speed from the first note, looping like the game. LOAD: a tape-loading noise (a
  held pilot tone, then "data": a random high note every row). GAME: the riff short and beepy on track 1, the
  bass plucking the riff's note on each beat an octave down, a "walking" groove (kick, kick-kick, snare), pew
  "jumps" at the end of each phrase. TECHNO: + four on the floor, claps on 2 and 4, the bass doubled, open hats,
  toms. DIE: game over - boot stomps and a falling tone. Order: LOAD G G T T T T G T T DIE = 20 patterns,
  2.1 minutes; 6 in the file. Checked: no rubs, no doubled drums, in range, cells ok.
  - **Second try, half speed then double** (5 Nov 01:15): "that's still same speed - it needs to properly
    double speed after a big build up and then drop double speed". GS: the riff at HALF speed (two rows a note,
    one on and one off; 4 patterns), the walking groove and the bass at the same slow pace. BU: a big build
    (2 patterns): the snare roll speeds up from every 8 rows to 4, 2, every row; the kick doubles; pews rise;
    2 rows of silence. Then the DROP: TECHNO with the riff at double speed. Later BD (the slow riff and bass,
    no drums), the build again, the drop again, game over. Order: LOAD GS BU T T T T BD BU T T T DIE =
    26 patterns, 2.8 minutes; 14 in the file. Checked: no rubs, no doubled drums, in range, cells ok.
  - **Third try, a proper Spectrum loading** (5 Nov 01:20): "an intro couple of patterns that mimic the ZX
    Spectrum loading - the students won't get it, their parents won't, but some grandparents and cool aunts and
    uncles will!". LOAD1-2 (about 13 s, track 1, hiss on track 6): the pilot tone (the real one is about 807 Hz;
    G#5 = 831 Hz) for 3 s, a short header burst, a pause ("Program: MANICMINER"), the pilot again, then the long
    data screech (the real data is a fast mix of about 1,000 and 2,000 Hz: C6 or B6 at random every row, never
    3 the same), a beat of silence, then the game. 27 patterns, 2.9 minutes; 15 in the file. Checked again.
  - **Fourth try, a proper screechy loading with an 11th instrument** (5 Nov 01:25): "it's kinda noise - we're
    restricting ourselves with these 10 instruments aren't we? now we're one tune per hex we could have more
    instruments. Let's try a proper screechy ZX Spectrum intro for 4 patterns - for an xm". New XM instrument
    **11, "Spectrum data"** (cell `wave spectrum_data`): real Spectrum tape bits - random bits, each one square
    pulse, a 0 = 855 T-states high + 855 low at 3.5 MHz (about 2,047 Hz), a 1 twice as long (about 1,023 Hz);
    6.5 s long, never looping (each pattern starts it again, as the micro:bit stops all sound at a pattern
    end). LOAD1-4 (about 26 s), all on track 1 (the Spectrum had one beeper): pilot tone 5 s (G#5), the header's
    data 1 s, a pause, the pilot 2 s, the data screech, silence. 29 patterns, 3.1 minutes; 17 in the file.
    **Needs code before it can play on the boards:** a 12th sound function for `wave spectrum_data` (idea: a
    square-wave sound expression warbling between about 1,000 and 2,000 Hz), and the tracker format doc and
    the converter would need to allow per-tune extra instruments. Only the XM for now.
  - **Fifth try, a noise instrument** (5 Nov 01:30): "the first pattern is fine for the opening tone, but then
    the Spectrum goes all noise - try a new noise instrument to mimic it". Instrument 11 is now **"Spectrum
    noise"** (cell `wave spectrum_noise`): 1-bit noise - a square wave, only full up or full down like the
    Spectrum's beeper, flipping at random moments (every 2 to 12 samples at 16,726 Hz: about 700-4,000 Hz), so no
    pitch at all, loudest around 1,000-2,000 Hz like a tape. Same 4-pattern loading. On the micro:bit it would
    be a sound expression with MakeCode's noise wave.
  - **Sixth try, three noise pitches** (5 Nov 01:35): "when it loads the pitch varies all over the place - how
    can we do that with our basic tracker? maybe 3 different noise pitches for 2 patterns before we pause and
    kick into the Manic Miner theme". Instrument 11 now has three pitches, like the toms have two: **C-4 =
    `wave noise_lo`** (about 1,000 Hz of screech), **G-4 = `noise_mid`** (about 1,600 Hz), **C-5 = `noise_hi`**
    (about 2,000 Hz): the same 1-bit noise sample, played faster on a higher note. LOAD1-3: pattern 1 as before
    (pilot, header, the pause begins), then the pilot again and two patterns of data, the pitch jumping between
    the three every 1-4 rows at random, then a short pause and the game. 28 patterns, 3.0 minutes; 16 in the
    file. Checked: no rubs, no doubled drums, in range, cells ok.
  - **Seventh try, the noise on four boards** (5 Nov 01:40): "use multiple micro:bits for the loading sound - a
    mix of the noises staggered". The data noise (header and data) now plays on tracks 1 and 3 (so 4 boards
    still have it) and 6 and 8 (extras): each board starts a row after the last, changes pitch at its own random
    moments, and never starts the same pitch as another board on the same row. The pilot tone stays on one
    board (track 1). Checked again.

### Song 7: Arirang, K-pop style (5 Nov 19:35) - dropped 8 Dec ("we don't need Arirang any more"; `.xm` in `_to_delete/`)
- Kuro: "one more song before we make an app/script to automate this. Any Japanese or Korean songs that might
  be well known?" Claude offered Sakura Sakura, Soran Bushi (taiko techno), Kojo no Tsuki (Taki, d. 1903),
  Yuyake Koyake (d. 1948), Arirang, Doraji Taryeong; ruled out Sukiyaki (1961), Gangnam Style and Baby Shark
  (Pinkfong's version; Kuro: "I'm avoiding Baby Shark for other reasons!"). Kuro: "Shame we can't Gangnam
  style" - copyright covers tunes, not styles - "Oppa Arirang style!"
- **Melody:** traditional Korean, from folktunefinder.com tune 7558 (ABC, "trad Korea", 3/4, G major
  pentatonic, 16 bars); a public-domain folk tune, so nothing to license.
- **The style:** K-pop. The 3/4 tune straightened into 4/4 (each bar keeps its long-short-short lilt; the triplet
  becomes three quick notes); chunky "horse dance" synth stabs on track 3 (rows 0, 3, 4, 6, alternating the
  chord's 3rd and 5th so they don't run together); a minimal verse (kick on 1 and the "and" of 3, a snap on 3,
  a sub bass in octave 3); the pre-chorus build (the tune's high second half, the snare speeding up, pews) cuts
  to two rows of silence - "OPPA!" - into the drop: four on the floor, the bass bouncing on the offbeats (octave
  3, track 5 doubling on the beats an octave up), trap-style hat rolls, claps; a breakdown; and the last drop a
  tone up (G to A major), very K-pop. Nothing from any K-pop song is used.
- Order: INT(2) V(4) BU(2) D(4) BR(2) BU(2) DK(4) DK(4) OUT = 25 patterns, 2.7 minutes; 19 in the file.
  Checked: no rubs, no doubled drums, in range (bass from C-3), cells ok, no repeated note back-to-back on one board.

### Song 6: Modern Major-General, patter drum'n'bass (5 Nov 17:45, draft `planning/mods/major_general.xm`)
- Kuro: "copyright is a pain - I want to show the students tunes from films or musicals, but even Les Mis is
  copyrighted". Claude: out of copyright with film/musical fame - Also sprach Zarathustra (2001), Ride of the
  Valkyries, The Entertainer, the William Tell finale, Carmen's Habanera, and Gilbert and Sullivan (Sullivan
  died 1900). Les Mis (1980) and O Fortuna (Orff, d. 1982) are not. In the club, UK copyright's "illustration
  for instruction" (CDPA s.32) may cover a short bit for teaching, never publishing. Kuro: "Pirates you say?
  Oh hella yes!"
- **Source of the notes** (Kuro: "if it's fair to use let's keep a reference copy - let's credit where it's
  due"): flutetunes.com's flute + piano MIDI was looked at first, but its terms (non-commercial personal /
  educational use only; no copying, distributing or deriving works) rule out keeping it or building on it, so
  it is NOT used. Instead: the **Gilbert and Sullivan Archive**, Pirates No. 13
  (https://gsarchive.net/pirates/web_op/pirates13.html), whose site is licensed **Creative Commons
  Attribution-ShareAlike 4.0**: its MIDI / karaoke file has the Major-General's line, the four chorus parts and
  piano as separate tracks, with the words. Claude read verse 1 of the Major-General's line (192 notes) and the
  chorus soprano line from it (in Claude's scratchpad `sullivan_data.py`). Verses 2 and 3 are the same tune,
  29,952 ticks apart. **Reference copy:** the browser can't save into the project, so Kuro to download
  `pp13.mid` (or `pp13.kar`) from that page into the project; credit it (G&S Archive, CC BY-SA 4.0) in the
  README when the tune is promoted. CC BY-SA: anything we make FROM their file must carry the same licence -
  we use only Sullivan's (public-domain) notes, but crediting them is right either way.
- **The style:** drum'n'bass. Track 1 = the Major-General's patter (two octaves up, E-flat, one note a row,
  exactly as Sullivan wrote it - checked: all 192 notes on their rows); track 3 = the chorus answering ("With
  many cheerful facts", "He is the very model"); repeated notes are passed between tracks 1 and 3 so they don't
  run together (checked: none left). A broken 2-step kick and snare, rolling hats, ghost snares (never four on
  the floor); one long deep bass note a bar, chosen to fit Sullivan's harmony; pirate cannons (low tom + kick +
  crash on three boards) start each section; drum fills where the piano plays between lines. Sullivan's eighth
  note is about 156 ms; ours is 200 ms, so a bit slower.
- Sections: INT (cannons, the beat builds) | VA verse 1, light (kick on 1 and 3, claps, the chorus with the
  2-step) | VB the full drum'n'bass verse, played twice | OUT (cannons, an E-flat chord). Each verse is 312 rows
  of Sullivan + 8 rows of fill = 10 patterns, so the verse patterns repeat. 33 patterns, 3.5 minutes; 23 in
  the file. Checked: no rubs, no doubled drums, in range, cells ok.
- **Second try, more bass** (5 Nov 17:50): "not bad - takes some time to recognise but the dnb underlying is
  good. Can we try some more bassy notes? I know the micro:bit isn't great with its tiny speaker but let's try".
  Track 2's bass is now an octave lower than any tune so far: **octave 3** (E-flat 3 = 156 Hz; notes used D#3,
  A#3, G#3, G-3, C-4). The speaker can't play that pitch itself, but a square wave is full of overtones, and the
  ear hears the low note from them (the "missing fundamental"). Track 5 doubles it an octave up on the kicks.
  **Needs code if kept:** the note table (`note_names` / `note_hz`) extended down to C-3 in this tune's program
  only, and the tracker format doc to say a tune may go below C-4. Checked: no rubs, no doubled drums, cells ok.

### Manic Miner: a real Spectrum loading (5 Nov 01:50) - abandoned 5 Nov 02:00
- Kuro: "it's a good start, but I want it to sound like the real Speccy loading - compare the basic micro:bit
  sounds with an XM", then "it still sounds noisy - needs some beepy bits - compare to real Speccy loading".
- **The real thing** (TZX tape format spec, the ROM loader): pilot pulses of 2168 T-states (807 Hz) for 5 s
  before a header, 2 s before data; two sync clicks; a 0 bit = two 855 T-state pulses (2,047 Hz), a 1 bit =
  two 1710 (1,023 Hz); 1 s pause after a block. A header is only 19 bytes (about 0.1 s). The data is NOT
  noise: a square wave flipping between the two pitches; a loading screen's blank areas (all 0s) give a clean
  2,047 Hz beep, solid areas (all 1s) a 1,023 Hz beep, detail a screech, and the colours (one byte repeated) a
  buzz - the "pitch all over the place".
- **What the micro:bit can do:** the Spectrum's beeper and the micro:bit's `ring_tone` / square-wave sound
  expressions are the same kind of wave; any exact frequency and any duration in ms are possible in a sound
  function. It can't flip pitch 1,000 times a second from code, but MakeCode's **warble** effect sets the pitch
  from sin(step) on whole steps (CODAL `SoundSynthesizerEffects.cpp`), which jumps erratically - probably the
  closest to the screech (to test on a board). The **noise** wave we used is hiss: the least Spectrum-like.
- **The draft:** XM instruments 11-15, each a square wave from the real timings - `wave pilot` (807 Hz),
  `wave data_0` (2,047 Hz), `wave data_1` (1,023 Hz), `wave data_mix` (real random bits: the screech),
  `wave data_buzz` (the byte 0x47 repeated: a buzz). LOAD1-4 on ONE board (track 1, like the Spectrum's one
  beeper - the 4-board noise was a big part of "noisy"): pilot 5 s, a one-row header, a 1 s pause, pilot 2 s,
  then the data in runs of 1-4 rows (beeps, screech; mostly buzz at the end), a pause, the game. The rest of the
  tune is unchanged. 29 patterns, 3.1 minutes. Checked: no rubs, no doubled drums, in range, cells ok.
- **Second draft, a real screen loaded for real** (5 Nov 01:55): "it just doesn't sound like a Spectrum loading".
  Why: runs of 200-800 ms of one beep are far too slow and tidy - a real loading changes every byte (about 6 ms),
  with the rhythm of the screen's "venetian blind" memory order. So the draft now builds a real 256 x 192 loading
  screen (a brick border, MANIC MINER in big letters, stars, a dotted floor, a solid air bar), lays its bytes out
  in the Spectrum's screen-memory order (thirds; pixel line 0 of every character row, then line 1 ...; then the
  768 colour bytes) and turns them into real tape pulses (sync pulses, 855/1710 T-states per half-bit), at
  33,452 Hz so a 0 bit's pulse is 8 samples (checked: 2,044 / 1,022 / 807 Hz). Instruments 11-15: `wave pilot`,
  `wave header` (the real 19-byte header, 0.10 s), `wave load_a`, `load_b`, `load_c` (one long stream cut in
  three, one per pattern, since each pattern starts its sound afresh): 47% of the picture loads (67% of it blank
  bytes: the whine), then 4 s of the colours (the buzz). On one board (track 1). The XM is now the TARGET sound:
  the micro:bit can't play a bit stream, so its recipe comes after (warble squares, to test).
- **Abandoned** (5 Nov 02:00): "OK nope - we tried but let's abandon this plan". Neither draft sounded like a
  Spectrum loading to Kuro. The draft XM is deleted (never committed); Claude's generators stay in the session
  scratchpad only. **The live Manic Miner is unchanged:** its loading uses the three noise sounds
  (`wave noise_lo/mid/hi`, staggered on four boards), as promoted 5 Nov 01:32, and still needs its real-board test.
- **What we learned, if we ever come back to it:** a real loading changes every byte (about 6 ms) - far faster
  than our 200 ms rows - so a tracker grid can only fake it; the micro:bit can't play a bit stream, and the
  closest it could get is probably square-wave sound expressions with the warble effect (untested). A recording
  of a real loading to compare against would be the first thing to get.

### Earlier summary notes (moved here from the summary 5 Nov 01:35)
**Everything promoted** (agreed 5 Nov 00:17: "good let's promote everything"; before that 4 Nov 22:19).
`planning/` holds only these notes; nothing is pending.

**Promoted 5 Nov 00:18: song 4, Midnight Diner.** `midnight_diner.py`, `mods/midnight_diner.xm`, `README.md` (four
tunes, hex links with MakeCode's names) and `docs/tracker_format.md` (3/4 bars, any number of patterns, the Midnight
Diner table): each matched its draft byte for byte, all links work, drafts removed. The hex
`hex/microbit-TB-midnight-diner.hex` came from Kuro's MakeCode project. **Still to do:** play it on the real boards.

**Promoted 5 Nov 00:24: a new README intro** ("the intro is weak - add that it's for teaching students about
coding, but not lame"): a table of micro:bits playing techno as a band, the Amiga tracker roots kept, and why: it's
for the coding club, the music is the hook for arrays, timing and radio, and it's all in Blocks to take apart.

**Live** (top level since 23:15): **one program per song, all 8 tracks**: `korobeiniki.py`, `canon.py`, `ode_to_joy.py`,
`midnight_diner.py`
(same tracker code, generic names `track1_p00` ..., no song screen: A = track, logo = conductor, B = play/stop).
The 8-channel `mods/*.xm`. `docs/guide.md` (for students), `docs/tracker_format.md`. Front page `README.md` with
"How to play". The old 3-song `main.py` and `hex/techno-bit.hex` were removed (in git history, the commit before).

**MakeCode projects** (made by Kuro, 4 Nov 22:36; in the front page and the guide):
Korobeiniki https://makecode.microbit.org/S54592-76373-74001-91871 ,
Canon https://makecode.microbit.org/S16435-66036-39782-77562 ,
Ode to Joy https://makecode.microbit.org/S92579-43021-82836-81182 .
Midnight Diner https://makecode.microbit.org/S89025-71001-08778-34052 (made 5 Nov 00:07; in the README draft).
Manic Miner https://makecode.microbit.org/S46227-98521-34187-17442 (made 5 Nov 01:28; hex `hex/microbit-TB-Manic-Miner.hex`).
**Hex names (5 Nov 00:15):** the hexes keep MakeCode's own download names: `hex/microbit-TB-Korobeiniki-Tetris.hex`,
`microbit-TB-canon.hex`, `microbit-TB-ode_to_joy.hex`, `microbit-TB-midnight-diner.hex` (the first three are the same
files as before, same md5, only renamed). README links updated; the old 3-song `microbit-Technobit.hex` is gone (settled).
(The original all-in-one project https://makecode.microbit.org/S26000-11508-29408-02742 is mentioned as history.)

**Not yet tested on the real boards** (checked only on the mock micro:bit):
1. Listen to the 8-track Canon and Ode to Joy in OpenMPT.
2. MakeCode on a student laptop: the three projects exist now (links above) - is Blocks fast enough? (About 4,000 blocks each now: all three have 8 tracks.)
3. The boards: 4 boards, 8 + a conductor, B on a single track.
4. ~~Download the three hexes~~ Done 4 Nov 22:49: `techno-bit/hex/korobeiniki.hex`, `canon.hex`, `ode_to_joy.hex` (back to MakeCode's names 5 Nov 00:15)
   (downloaded from the three MakeCode projects; renamed from MakeCode's `microbit-TB-...` names). Measured:
   **about 111 KB free** in each (the 3-song hex had 46 KB). If something's wrong, the tested 3-song `main.py`
   and its hex are in git history.

**Song 4 (promoted 5 Nov 00:18; drafted 00:10):** Midnight Diner. Kuro, 00:01: "that's pretty smooth". Drafts in `planning/`:
`mods/midnight_diner.xm` (the sixth try), `midnight_diner.py` (built from it: the tracker code is identical to `canon.py`, checked
by AST; on the mock micro:bit every track plays exactly what the XM says, 179.2 s, all tones found), `README.md`
(a fourth row in the tunes table, "four tunes"; the MakeCode link says "to come") and `docs/tracker_format.md`
(waltz bars across patterns, any number of patterns, a Midnight Diner pattern table). **Next:** Kuro makes the
MakeCode project from `planning/midnight_diner.py` and downloads `hex/microbit-TB-midnight-diner.hex`; Claude puts the link in, then we promote.
Renamed 5 Nov 00:06 ("rename all the 'diner' to 'midnight diner'"): the tune is **Midnight Diner**, the files
`midnight_diner.py`, `mods/midnight_diner.xm`, `hex/microbit-TB-midnight-diner.hex` (the XM's title too; older notes updated).

**Song 5: Bella Ciao, Latin techno - dropped** (5 Nov 00:45, "that doesn't work as techno - reverse ferret and
abandon all that"). The draft `.xm` is deleted (never committed); what was tried is under "Song 5" below.

**Song 5 (drafted 5 Nov 01:45): Manic Miner.** Kuro, 01:22: "that's good - let's make the code and update
documentation". Drafts in `planning/`: `manic_miner.py` (the tracker code + **three noise sound functions**
`play_noise_lo/mid/hi` and their three lines in `play_note`; nothing else changed - checked by AST against
`canon.py`; on the mock micro:bit every track plays exactly what the XM says, 179.2 s, and the noises play at
1,000/1,600/2,000 Hz), `mods/manic_miner.xm` (14 patterns: the 2 unused breakdown patterns dropped, it plays
exactly the same), `README.md` (five tunes, a Manic Miner row: hex and MakeCode "to come"; extra sounds per
tune) and `docs/tracker_format.md` (extra sounds a tune can bring, the noise waves and LEDs, XM instrument 11,
a Manic Miner pattern table). **Decided by Claude:** only `manic_miner.py` gets the noise sounds - the other four
programs stay as they are, so their MakeCode projects don't need remaking. **Next:** Kuro makes the MakeCode
project from `planning/manic_miner.py`, downloads the hex, tests on the boards; then we promote. (MakeCode project
and hex done 01:28; the README draft has both.)
The other two candidates were dropped 5 Nov 02:05 (no programs were ever made for them; their XMs are in git at
`b337ad6`): `mountain_king.xm` (stomping build) and `drunken_sailor.xm` (robot electro).

### No template (4 Nov 22:00)
- No separate template program or template `.xm`: the song programs share identical tracker code, so **any song
  program is the template** (swap in different patterns = a new tune), and **any song's `.xm` is the template
  `.xm`** (copy it: it already has the 10 instruments, speed 12 / tempo 150, 32-row patterns, 8 channels).
- So the XM converter can take any song program as its base.

### 8-track Canon and Ode to Joy (4 Nov 21:55, in `planning/`, to test)
- Same idea as the 8-track Korobeiniki: **tracks 1-4 byte for byte as before** (4 boards sound exactly the
  same), tracks 5-8 only add **drums and bass**: 5 a second bass line (root / fifth / octave, short notes),
  6 hats and snare, 7 toms and claps, 8 crashes, extra kicks, open hats, pews. Every extra board plays in every
  pattern, starting small and growing towards the drops.
- In each song's style: the Canon's drops get the straight drive (offbeat octave bass, snare on 2 and 4);
  Ode to Joy's drops follow its half-time 3+3+2 (bass an octave above the kick, snare on the backbeat, a kick
  pick-up into each bar). Fills on the Canon's D2/D2x and Ode's tom-cascade drops (D4, KA2).
- The extras stay silent where the tune goes quiet: the beat before the Canon's drops (BU2, RLD), Ode's
  half-bar stop in D2 (only the melody carries on) and the silent beat after its build.
- Made by `add_8ch_extras.py` (scratch, not in the project): reads the 4-channel .xm, copies channels 1-4 and the
  instruments, adds 5-8 from a short description of each song (sections, chords per half bar, quiet rows).
- Checked: tracks 1-4 and the instruments identical to the 4-channel files; no semitone clashes; no drum doubled
  on a row; tones C-4..B-6; no extras in the quiet rows; every extra pattern has sound; the programs' tracks
  0-4 = the 4-track programs, tracks 5-8 = the new .xm, the same sounds per track as the .xm.
- **To test:** listen in OpenMPT (and with 5-8 muted = as before), then on 8 boards + a conductor.

### One program per song (4 Nov 17:40, in `planning/`, to test)
- Why: MakeCode was too slow on student laptops with all three songs (256 arrays, about 8,000 blocks).
- **Three programs, named after the song:** `techno-bit/korobeiniki.py`, `canon.py`, `ode_to_joy.py`, with
  `mods/<song>.xm` and `hex/<song>.hex`. No `main.py` (MakeCode still calls its file main.py inside a project).
- **Generic names:** `track1_p00` ... `track8_p15` (one pattern of one track), `track1_patterns` ... (a track's
  list; `track0_patterns` = the metronome), `song_tracks[track][pattern]`, `song` (the order list), functions
  `create_track1_patterns()` ..., `create_patterns()`, `create_song()`. Each song's patterns are numbered 0-15.
- **No song screen:** A = next track (1-8), logo = conductor (0), B = play the song (conductor: broadcasts;
  other tracks: plays that track alone), B again = stop; boards following the conductor join by themselves.
- **Tracker code identical in all three**, made by a script from the tested `techno-bit/main.py` (its arrays
  taken from running it), so nothing can drift. The only code changes: `show_song_name` gone, and the song
  choice taken out of the A button, the logo, `on_forever` (B) and `on_forever2`.
- Checked on the mock micro:bit: each program's arrays and song order = the live program's exactly; the same
  sounds on every track 0-8; tracks 5-8 of the 4-track songs share tracks 1-4's arrays; no variable problems;
  the radio scenarios (lost numbers, lost "end song", B mid-song) behave as before.
- **To test:** each in MakeCode on a student laptop (Blocks speed: Korobeiniki is the biggest, about 4,000
  blocks), then on the boards: 4 boards and 8 boards + a conductor, B on a track plays that track alone.

### One song per project + XM converter (4 Nov: first attempt; the converter part is for later - files in git at `f50c8f5`)
- MakeCode got very slow with 3 songs (256 arrays, ~8,000 blocks). Arrays stay (students see them in Blocks),
  so: **one MakeCode project per song**, flashing the boards to change song. **Shared tracker code**: every
  song project is the same base program with different arrays.
- **Base** = `planning/main.py` (to become the root `main.py`): the live code with only Tetris
  (Korobeiniki, 8 tracks). The song screen is gone: A = next track, logo = conductor, **B = play the song**
  (B again = stop; on a board following the conductor, B = back to the track screen). Everything else
  (radio, no "start song", waiting row, band 24, LEDs, sounds) is unchanged. No song symbols (one song a hex).
  Arrays are numbered: `lead_00` ... `lead_15`, `acid_00` ..., tracks `lead acid vox drums bass2 kit2 perc
  hits`; `song` is the order list; `song_tracks[track][pattern]`. 98 KB instead of 195 KB.
- The song lives only in `create_<track>_patterns()`, `create_patterns()`, `create_song()` and their
  declarations; the converter replaces exactly those (found by name, so MakeCode's re-ordering doesn't matter).
- **Converter** = `planning/tools/xm_to_makecode.py` (Python script, decided 4 Nov: simple, and students can
  read it): `python xm_to_makecode.py tune.xm --base main.py --out tune_main.py`. Checks the tune follows the
  rules (4 or 8 channels, 32 rows, instruments 1-10, C-4..B-6, tom/pew/hoover pitches, no volume/effects,
  speed 12 / tempo 150, size) and reports problems by pattern / row / channel. 4 channels: tracks 5-8 play
  tracks 1-4.
- Checked: Tetris in the base = the live Korobeiniki arrays and order exactly; converting the Canon and Ode to
  Joy XMs reproduces the live arrays and orders exactly; Tetris -> Canon -> Tetris gives the identical file;
  all three play the same sounds per track as their XMs; no variable problems; radio scenarios (lost numbers,
  lost "end song", B mid-song) behave as in the live code.
- **Documentation first** (asked 4 Nov): `planning/xm_converter.md` - the rules for a tune, how the
  converter is run and used, what it writes, the changes it asks of the draft converter, open questions.
  The code above is a draft until that document is agreed. Decided: song programs live in **`mods/` in the
  project root** (mirrored in `planning/mods`): each `.xm` with its converted `<name>_main.py` next to it; the root
  `main.py` is the base (Tetris); the converter and `template.xm` in **`tools/`** (decided 4 Nov): `python tools/xm_to_makecode.py mods/my_tune.xm`.
  Anyone can run anything (it's all GitHub), but **nobody should be blocked by Python**: two ways to make a
  tune - edit the arrays in Blocks (no tools), or OpenMPT + converter; a **converter web page** (drop in an
  `.xm`, copy the Python out) is planned after the Python converter works.
- Next: agree `xm_converter.md`; then step 2 the template XM (4/8 channels, the 10 instruments, 32 rows, speed 12 / tempo 150); then docs
  (README controls without the song screen, format doc: one song per project, the converter).

### Radio: no "start song", B fix, dim waiting row (4 Nov, tested and live in `main.py`): `main_no_start_song.py`
- Based on the current `main.py` (8 tracks, band 24, power 7). After "8-track Tetris works!" the radio was
  still the weak spot, so: simpler messages, and a way to SEE when a board is waiting.
- Messages now: **a number** = play this pattern and stay in the song; **`end song`** = after this pattern go
  back to the track screen; **`stop`** = stop now and go back. "start song" is gone: any number puts a board
  in the song (`receiving_song = True`), so a board can't miss the start of a song.
- **B fix**: B on a board that's following the conductor (`receiving_song`) now leaves the song and goes
  back to the track screen. Before, B mid-pattern did nothing visible (the board waited for the next number),
  and after a lost "end song" B opened the song screen while the board was still stuck in the song.
  Known and accepted: if the conductor is still playing, that board rejoins at the next pattern. To take boards
  out of a song that's still playing, stop the conductor.
- **Dim waiting row** (`show_waiting`): when a pattern ends and the next number hasn't arrived, the other
  LEDs on the top row light at `bright_wait` = 30 (around the track LED; only plots, no pause). The next
  pattern's `clear_screen` turns them off. Normally a board waits 1-5 ms (invisible), so the row only shows a
  lost number (for one pattern) or a lost "end song" (until B). Tune `bright_wait` on the boards: it has to
  look dimmer than tracks 5-8's half-bright track LED.
- Simulated (conductor + 2 boards, the same message lost in both versions):

  | Lost | Old code | New code |
  |---|---|---|
  | nothing | plays everything | plays everything |
  | "start song" | plays everything | (no such message) |
  | pattern 0's number | joins at the 2nd pattern | joins at the 2nd pattern, dim row while waiting |
  | a number mid-song | drops that pattern silently | drops that pattern, dim row while waiting |
  | "end song", then B | B opens the song screen, board still stuck in the song | dim row until B, then the track screen |
  | B mid-song | nothing visible | track screen, rejoins at the next pattern |

  So the new version never plays worse, shows when a board is waiting, and B always works. Correction: in the OLD code a lost "start song" did NOT spoil the song in the
  simulation (the next number arrives just before a board finishes, because boards run behind the
  conductor), so removing it is a simplification, not a big fix. The B fix and the waiting row are the gains.
- Later, if numbers are still often lost: send each one twice, with the song position so a repeat isn't
  replayed (patterns can legitimately repeat, e.g. INT1 INT1). Counting misses and logging (V2 data logger)
  also parked.

### Radio band (4 Nov, being tried): group 23, **band 24**
- Testing at home was unreliable: boards seemed dead, then played after being moved. The room is full of
  2.4 GHz wireless (Wi-Fi, Bluetooth, 2.4 GHz joypads ...) and "away from other wireless" isn't an option.
- `radio.set_group(23)` only filters messages; it doesn't change the frequency. `radio.set_frequency_band(n)`
  does: 2400 + n MHz, n = 0-83, default 7 (right on Wi-Fi channel 1).
- Picking a band: Wi-Fi channels 1 / 6 / 11 / 13 cover about 2402-2422 / 2427-2447 / 2452-2472 / 2462-2482 MHz.
  Gaps: bands 23-25 (between 1 and 6), 49-50 (between 6 and 11), 75-79 (above 11, only if nobody uses 13).
  Bluetooth hops over the whole band (brief collisions, can't be avoided) but advertises on fixed 2402, 2426,
  2480 MHz, so avoid bands 2, 26, 80. **24** is the middle of the first gap (23 is nearer Wi-Fi 1, 25 is
  nearer Bluetooth's 2426). Group 23 + band 23 was tempting (fnord), 24 is the safer bet.
- Band 24 and transmit power 7 are in `main.py` (4 Nov) and in `main_8_tracks_v3.py` (added 4 Nov, same place:
  straight after `radio.set_group(23)`). Fair test: conductor + one board, same spot, a whole song per band, listen for dropouts.
- Testing rig (4 Nov): the boards are now mounted on a board, close together and in fixed places (safe from
  cats jumping on the table), so radio tests are repeatable from one run to the next.
- `radio.set_transmit_power(7)` (the maximum) is the other idea, not tried yet.
- `radio.set_transmit_serial_number` (asked 4 Nov): adds the sender's serial number to every packet so a
  receiver can tell boards apart. Not needed - only the conductor sends.
- The README drafts and the format doc draft already say group 23 + band 24.

---

## Known limits

- **First pattern** of a song can start up to ~20 ms late on some boards (they are idle in `forever` when it
  starts). Only the opening beat; fix later if it is audible.
- **Conductor switched off mid-song**: the other boards keep waiting for a number. Resetting them fixes it.
- **Block layout** can't be set from Python. Paste, then right-click > Collapse Blocks, then Format Code (F),
  then save/share from MakeCode so students open the arranged project.
- **Big file**: about 2,000 array entries; MakeCode may be slow converting it to Blocks.

---

## To do

Moved to `PLAN.md` (3 Dec 2026). The old list here (5 Nov) was out of date: the XM converter it listed is done
(`tools/xm_to_program.py`, with `check_tune.py` and `mock_microbit.py`). Finished items: see "Done" and the
Decisions above.

---

## Done

- Tracker format documented, with a student version and a short "what is a tracker" intro.
- Existing code converted to the format: XM note names, name/Hz lookup tables, 12 agreed sounds, shared LEDs.
- The tune hardcoded from the XM (64 pattern arrays checked cell by cell against the XM).
- Single-character display, XM track order.
- Radio sync without the wait (message always interrupts). Working on the real boards.
- `play_note` uses substring blocks instead of Python's `split` (adopted in `main.py`, 1 Nov).
- Song 2 XM (Canon in D, bhangra techno) generated, checked and listened to in OpenMPT.
- Song 2 added to the code as song `+` (`main_two_songs.py`, adopted in `main.py`): all 64 Canon arrays match the XM; both songs
  checked on the mock micro:bit.
- Song 3 chosen: Ode to Joy, drum-heavy synthwave (v3), after trying New World, Bella Ciao (techno and
  synthwave) and three Ode to Joy styles; v1 -> syncopated -> v2 "everything at once" -> v3 more drums.
- Songs-only controls and Ode to Joy as song `#` (`main_three_songs.py`, copied to `main.py` 1 Nov, untested on
  the boards): the pattern screen removed; all 64
  Ode to Joy arrays match the XM; all three songs checked on the mock micro:bit (same sounds per track as
  their XMs) and the buttons simulated (track, conductor, song choice, play, radio messages).
- README draft updated for three tunes, the songs-only controls and tracks 1-8.
- Format doc draft updated: three tunes, tracks 5-8 and the "take away 4" rule, patterns by number (0-47)
  with an Ode to Joy table, the track LED.
- 8 tracks: Korobeiniki 8-channel XM v3 (tracks 1-4 unchanged, extras = drums and bass) and
  `main_8_tracks_v3.py`; checked on the mock micro:bit. Agreed 1 Nov ("a nice mix"); to test on the boards.
- Tidied (1 Nov): only the files in use are at the top of `planning/` and what was `Claude/mods`; earlier
  steps and tries moved to `old/` (the `old` folders were deleted on 4 Nov: they are in git history).
- Demo video shrunk from 87 MB to 9 MB (720p MP4) and shown in the README on GitHub; the 87 MB original removed.

---

## Checked in the MakeCode source

From `microsoft/pxt-microbit` and `microsoft/pxt` on GitHub, in case the questions come up again:
- `basic.forever` sleeps 20 ms between runs.
- `plot x y brightness` exists (Advanced > LED), brightness 0-255.
- Sound expressions: frequency 0-5000, volume 0-255, duration 1-9999 ms.
- Python's `str.split()` becomes the hidden helper `_py.py_string_split` (no block); `"abc".substr(2, 2)`
  becomes the "substring of ... from ... of length ..." block (`pxt/libs/pxt-python`, `pxt/tests/decompile-test`).
- Pasted Python is laid out by "Format Code": on start first, then events, then functions in file order,
  flowed left to right in rows. The workspace menu has Format Code, Collapse Blocks, Expand Blocks.
