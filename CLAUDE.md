# Techno:bit: notes for Claude

Techno:bit is a chiptune/techno demo for a student coding club. Up to 9 BBC micro:bit V2s play one tune together:
one **conductor** (track 0) broadcasts pattern numbers by radio and plays a metronome, and up to 8 **players** each
play one track through the built-in speaker. Tunes are written as `.xm` tracker files (OpenMPT) and turned into
MakeCode Python that must stay **Blocks-compatible**, because students read and change it in MakeCode Blocks.

**New focus (Dec 2026): the single-board version.** One micro:bit V2 plays a whole 4-voice tune on its own,
mixing the voices in **MicroPython** (not MakeCode: MakeCode can't mix sounds). The band version above is
**parked**: it stays as it is and keeps working. The Blocks rules, the band's tracker format and its checks
below are for the band programs only; they don't apply to the MicroPython player. See `PLAN.md`.

Kuro wants to **understand everything** and be able to explain it to students, so:
go slowly, explain what you're doing and why in plain words, and avoid big unexplained code drops.

At the start of a session read `PLAN.md` (what's next, in order) and the **Summary** section of `NOTES.md` (the
full history of decisions: what's live, what changed lately and why).

---

## Layout

```
README.md                  the front page: what Techno:bit is, the two versions, links into each
band/                      the band version (8 boards, MakeCode; parked Dec 2026), everything in one folder:
  README.md                  the guide for students (what it is, the tunes, how to play, how it works)
  programs/                  one program per tune: korobeiniki.py canon.py ode_to_joy.py midnight_diner.py
                             manic_miner.py major_general.py
  hex/                       the same programs, ready to flash (MakeCode's download names: microbit-TB-<project>.hex)
  mods/                      the tunes as .xm files (the master copy of each tune)
  docs/tracker_format.md     the tracker format: cells, notes, sounds, tracks, LEDs, radio, a pattern table per tune
  tools/                     Python tools for making tunes (see tools/README.md): xm.py, check_tune.py,
                             xm_to_program.py, mock_microbit.py
  media/                     the demo video
single/                    the single-board version (one board, MicroPython; the focus now):
  README.md                  what it is, how it works, the player, the tests
  test_1_board.py ...        tests 1-6 (phase 1: how to mix 4 voices); kept, each taught us something
  test_6_four_voices.py
  docs/song_format.md        the song format (version 2)
  docs/speaker_wiring.svg    a clip-on speaker on pin 0 (diagram for README's "A louder speaker")
  docs/headphones_wiring.svg  wired headphones on pin 0 (diagram for README's "Headphones")
  docs/oled_wiring.svg       an OLED screen through a breakout, pins 19/20 (diagram for README's "An OLED screen")
  docs/strip_wiring.svg      an LED strip on 3V, GND and pin 1 (diagram for README's "An LED strip")
  player/                    the player (main.py, fully explained), a song (song.py, text: the master copy),
                             song.bin (the song compiled: what the player reads), and oled.py (optional: an
                             OLED screen showing the song; marked "# [tracker]" ... "# [end]" so only the effects
                             picked go on the board), and strip.py (optional: an LED strip on pin 1, marked
                             the same way: meter, rainbow, tracks)
    editor/                  main.py without comments (tab-indented) + song.bin, for python.microbit.org
  tools/compile_song.py      song.py -> song.bin: checks the song (errors with line numbers) and packs it
  tools/make_editor_copy.py  makes player/editor/; --check says whether it (and player/song.bin) is up to date
  tools/band_to_song.py      a band tune's tracks 1-4 -> songs/<name>.py, the band's sounds as instruments
  tools/check_tracker.py     checks tracker/ still matches compile_song.py and main.py exactly (needs Node.js)
  tools/check_import.py      checks tracker/import.js: the band's .xm files and test .mod/.xm files (needs Node.js)
  tools/check_oled.py        checks tracker/oled.js (the pretend OLED screen) draws what player/oled.py draws, and
                             the board's shortened copies too (needs Node.js)
  tools/check_strip.py       checks tracker/strip.js (the pretend LED strip) lights what player/strip.py lights, and
                             the board's shortened copies too (needs Node.js)
  songs/                     whole songs, each with its .bin, old-school tracks: korobeiniki and canon (arranged from
                             the band's notes), neon_grid, pixel_quest, starfield (new tunes), and six winter songs
                             (jingle_bells, deck_the_halls, we_wish_you, carol_of_the_bells, maoz_tzur,
                             skaters_waltz; the 3/4 ones have 48-row patterns), and eight made in the Beat
                             maker (first_beats: what a first visit opens; robot_dance, night_drive, sad_robot, and
                             4 traditional: twinkle_twinkle, mary_had_a_little_lamb, london_bridge,
                             au_clair_de_la_lune: made by a script driving the Beat maker's own code); the tracker's
                             Examples menu (tracker/examples.js, made by make_editor_copy.py: run it after changing them)
tracker/                   the tracker web page for writing single-board songs (index.html: open it in a browser):
                             song.js = compile_song.py in JavaScript, player.js = main.py's sound in JavaScript,
                             sets.js = sets of instruments, tracker.js = the page, beats.js = the Beat maker (a
                             MakeCode-style grid of beats, the page's other mode; a first visit opens it),
                             import.js = .mod/.xm import,
                             tour.js = "Show me" (a guide that drives the page), share.js = Share (the whole
                             song packed into a link, #1..., shown as a QR code: nothing uploaded), oled.js = oled.py's drawing in
                             JavaScript (the pretend screen), strip.js = strip.py's colours in JavaScript (the
                             pretend LED strip);
                             board_player.js (the player shortened: names made short, line for line the
                             same, so songs get ~12 KB), board_oled.js (oled.py shortened, one copy for each
                             choice of effects), board_strip.js (strip.py shortened, one copy for each effect)
                             and examples.js are made by make_editor_copy.py; lib/ = the micro:bit
                             Foundation's libraries (WebUSB send, files into MicroPython's hex), qrcode.js (MIT) and MicroPython
                             v2.1.2's hex, for Send to micro:bit and Download .hex (how to rebuild: tracker/README.md)
tests/                     the tests (README.md says what each checks): run_tests.py runs them all
                             (`python tests/run_tests.py`, `--quick` skips the slow ones): the checks in
                             single/tools/, and check_songs.py (every example and import:
                             compiles the same in Python and JavaScript, fits, sounds as saved in songs_sound.json;
                             after changing a sound on purpose: `python tests/run_tests.py --update`), and
                             check_song_errors.py (27 songs with a mistake: both compilers give the right message),
                             and page_tests.js (the tracker page in a hidden, muted Chrome, driven by browser.js;
                             `node tests/page_tests.js keys` runs one; a failure saves tests/failures/<name>.png),
                             and check_band.py (the band's 6 tunes through check_tune, xm_to_program, mock_microbit)
.github/workflows/tests.yml  GitHub Actions: run_tests.py on every push to main (the README's badge)
CLAUDE.md, PLAN.md, NOTES.md   for working on the project with Claude: these instructions, what's next, and our
                           running notes (the history)
_to_delete/                (not part of the project; in .gitignore) things Claude has moved out, for Kuro to
                           delete by hand
```

The path on Kuro's PC is `C:\Code\microbit\Techno;bit` (note the semicolon). GitHub: `mtg101/Techno-bit`.

## How we work (agreed: keep to this)

- **Work directly in the project.** (Until Dec 2026 changes were drafted in a `planning/` folder and "promoted";
  that's gone. Git is the safety net now.) Make the change, check it, then tell Kuro what changed and why.
- **Kuro reviews and commits** in VS Code (with **Stage All**, so moves show as renames). Don't commit or push
  unless he asks. When he asks, suggest a commit message.
- **Never delete files or folders yourself.** Move them into `_to_delete/` at the top level (make it if needed);
  Kuro deletes them by hand. It's in `.gitignore`, so it never gets committed.
- **No `old/` folders or `_old` copies:** git keeps the history.
- **Explain as you go.** Kuro wants to understand every change well enough to explain it to students: say what
  you're about to do, do it in small steps, and say what changed. For big or risky changes (the tracker code, all
  the tunes at once, the radio), say the plan first.
- **Check before handing over:** run `python tests/run_tests.py` (all of it, or `--quick` for a small change
  that can't touch the sound or the page) and say how it went; check every link in the docs still works. For
  band tunes, also "Checks" below.
- **Tests come with the work:** a new feature comes with a test that checks it (a page feature: a test in
  `tests/page_tests.js`; a song-format or player change: a song or a case in check_songs / check_song_errors). A
  bug fix comes with a test that would have caught it: run it before the fix (it fails), then after (it passes).
  When a test is added, check it catches a break: break the thing on purpose, see it fail, put it back.
- **A failing test is never made to pass by changing what it expects**, unless the change is on purpose: then
  say so (a sound changed on purpose: `--update`, after Kuro has heard it).
- **GitHub runs the tests on every push** (`.github/workflows/tests.yml`). After a push, check the run
  (`gh run list --limit 1`); if it fails, tell Kuro what failed and fix it.
- **Keep `NOTES.md` and `PLAN.md` up to date** as you go. NOTES: what was decided, Kuro's words (quoted), what
  was checked; keep its Summary current. PLAN: only what's still to do (no Done list): take a step off once it's done (its record goes in NOTES), add new ones. The student-facing docs (README.md, band/README.md, band/docs/, band/tools/README.md, single/README.md, tracker/README.md, tests/README.md) must always match
  what's in the project.
- Line endings: the repo has CRLF files that git shows as modified when only line endings differ. That's
  harmless; check with `git diff --ignore-cr-at-eol`.

## Code rules (MakeCode Python, Blocks-compatible)

- Only use what MakeCode can show as real blocks: no `.split()`, `.find()`, `.strip()`, `.join()`, lambdas,
  imports or other hidden Python helpers. `play_note` picks a cell apart with substring blocks by position.
- **MakeCode reorders functions when it exports Python**, so compare programs by what they do (parse with
  `ast`, compare by function/variable name), never by text position.
- **One program per tune, same tracker code in all.** Only these differ between programs: the pattern arrays
  (`track1_p00` ...), the lists (`trackN_patterns`, `song_tracks`), the order list `song`, and any extra sounds a
  tune brings (so far only `manic_miner.py`: `play_noise_lo/mid/hi` plus their lines in `play_note`).
- Generic names: arrays `trackN_pXX`; lists `trackN_patterns` (`track0_patterns` = the metronome);
  `song_tracks[track][pattern]`; `song` = the order list; functions `create_trackN_patterns()`,
  `create_patterns()`, `create_song()`. A 4-track tune uses "take away 4": tracks 5-8's lists point at tracks
  1-4's arrays.
- Controls: **A** = pick the track (1-8), **logo** = conductor (0), **B** = play (on the conductor it starts
  everyone by radio), **B** again = stop. There's no song screen. Players join when they hear a pattern number.
- Radio: group 23, frequency band 24 (2424 MHz), transmit power 7. Messages: a pattern number, `end song`,
  `stop`. No "start song" message. A number always interrupts what a board is playing. A board that missed a
  number shows a dim top row; B on a board following the conductor returns it to the track screen.
- Timing: each row waits until 200 ms have passed since the row started (clock-based, not code-length-based).
- Each program has about 111 KB of flash free; MakeCode gets slow on student laptops above ~4,000 blocks.

## The band's tracker format (details in band/docs/tracker_format.md)

- A cell is `tone D-6` (note), `wave kick` (sound), `x` (silence) or `-` (carry on).
- Row = an eighth note = **200 ms** (150 BPM); pattern = **32 rows**. XM speed 12, tempo 150.
- **Each pattern starts fresh:** the micro:bit stops all sound at a pattern end, so a held note must be struck
  again on row 0 of the next pattern.
- Notes: **C-3 to B-6** (48 notes; `note_names` / `note_hz` in `create_tones`). Octave 3 is the bass octave: the
  speaker can't really play it, but the square wave's overtones carry it. **Tracks 1 and 3 stay at E-4 or above**
  (lead and voice lane); bass tracks may go down to C-3. XM note number = MIDI note - 11 (C-4 = 49).
- XM instruments: 1 tone; 2 kick; 3 snare; 4 clap; 5 hat; 6 open hat; 7 crash; 8 tom (C-4 low / G-4 high);
  9 pew (C-4 low / C-5 high); 10 Hoover (E-4 / A-4); 11 Manic Miner's noise (C-4 / G-4 / C-5). No volume column,
  no effects. Every note needs its instrument number.
- **Tracks 1-4 make the whole tune; tracks 5-8 are extras** (drums and bass, growing towards the drops), so the
  tune works on 4 players or 8. Track 5 often doubles track 2's bass an octave up.

## Checks before handing over a tune or program

Use the tools (plain Python 3, nothing to install; run from the `band/` folder, `cd band` first: the paths in the
band sections of this file are all inside `band/`):

```
python tools/check_tune.py mods/x.xm                      # the rules: problems and warnings
python tools/xm_to_program.py mods/x.xm                    # .xm -> programs/x.py (tracker code from programs/
                                                           #   korobeiniki.py; --base programs/manic_miner.py for
                                                           #   the noise sounds; --out to write somewhere else)
python tools/mock_microbit.py programs/x.py mods/x.xm      # runs it on a pretend micro:bit, checks it matches
```

`xm_to_program.py` turns each live `.xm` back into exactly the live program (byte for byte): keep it that way.
`xm.py` reads and writes `.xm` files, for scripts that write tunes. What the checks mean:

- **No semitone rubs:** no two sounding tones a semitone apart (by pitch class).
- **No doubled drums:** never the same drum on the same row on two tracks.
- **No repeated note back-to-back on one board:** two 1-row notes of the same pitch run together into one long
  note on the micro:bit. Cut the first one short, or hand the repeat to another board (track 1 <-> 3).
- Notes in range (above), every cell a valid Techno:bit cell, quiet rows kept quiet.
- Programs: every array matches its `.xm` cell for cell; every track plays the XM's sounds (a mock micro:bit run);
  every tone finds a frequency; the tracker code is identical to the other programs (AST); no non-block Python.

## Tunes, MakeCode projects and sources

| Tune | Style | MakeCode |
|---|---|---|
| Korobeiniki (Tetris) | techno | https://makecode.microbit.org/S54592-76373-74001-91871 |
| Canon in D | bhangra techno | https://makecode.microbit.org/S16435-66036-39782-77562 |
| Ode to Joy | drum-heavy synthwave, key change | https://makecode.microbit.org/S92579-43021-82836-81182 |
| Midnight Diner ("Pretty Maid Milking Her Cow") | waltz techno in 3/4 | https://makecode.microbit.org/S89025-71001-08778-34052 |
| Manic Miner (Grieg's Mountain King) | Spectrum game techno, noise tape loading | https://makecode.microbit.org/S46227-98521-34187-17442 |
| The Modern Major-General (Sullivan) | patter drum'n'bass | https://makecode.microbit.org/S48230-90942-42245-11074 |

Kuro makes the MakeCode projects (paste the program into Python, switch to Blocks) and downloads the hexes.

**Copyright:** only out-of-copyright melodies (UK rule: composer dead 70+ years; traditional tunes are fine), and
only the melody, never someone's recording or arrangement. Copyright covers tunes, not styles, so "in the style
of" is fine. Credit sources. The Modern Major-General's notes came from the Gilbert and Sullivan Archive
(gsarchive.net, CC BY-SA 4.0), credited in the README. **flutetunes.com's terms forbid copying or deriving works:
don't use it.** Tried and dropped: Bella Ciao (three times), Toccata, a "real" Spectrum loading, the Mountain King
and Drunken Sailor candidates, Arirang (K-pop style; dropped Dec 2026).

## Where things stand

See `PLAN.md`. In short (12 Dec 2026): the band's six tunes are tested on the real boards, and the band is parked.
The focus is the single-board MicroPython player. Done (12 Dec): the sound (tests 1-6: notes are exact loops
started by a song clock), song format v2 (`single/docs/song_format.md`: each song's instruments are a wave plus
volume/pitch/duty envelopes, one number a tick; the player has no sounds built in), and the player
(`single/player/`), with most effects (pitch slides parked). The player reads `song.bin`, compiled from the text
`song.py`. After changing the player or the song, run from `single/`: `python tools/compile_song.py`, then
`python tools/make_editor_copy.py` (and `--check`). Flash from VS Code with `C:\bin\microbit_flash.py main.py
song.bin` (when files don't fit it strips comments and indents with tabs). PC checks: run the player with
pretend `audio`/`microbit` modules and compare every sample with a saved run. `single/songs/korobeiniki.py` is the first whole song (the
band's tracks 1-4, by `tools/band_to_song.py`). **The tracker page** (`tracker/`, first version 12 Dec): a tracker
in the browser that edits, plays and saves our songs, online at https://mtg101.github.io/Techno-bit/tracker/ (GitHub Pages, from `main`:
a push updates it). Its `song.js` and `player.js` are JavaScript copies of
`compile_song.py` and the player's sound: **change them together** with the Python, then run
`python tools/check_tracker.py` (from `single/`: same bytes, same samples); after changing `import.js`, run
`python tools/check_import.py`; after changing `oled.py` or `oled.js`, run `python tools/make_editor_copy.py` and
`python tools/check_oled.py`; after changing `strip.py` or `strip.js`, the same with `python tools/check_strip.py`.
Test the page headless (Chrome
`--headless=new --mute-audio` driven over its debugging port), never on Kuro's screen and never out loud: headless
Chrome still plays through the PC's speakers. Next, in `PLAN.md`. Listening tests for Kuro go on a local
web page (players, questions, a copy-answers button). The band's next ideas (a tune-making app, NeoPixel strips)
wait under "Parked" in `PLAN.md`. The one-off scripts that generated each tune's `.xm` were not kept: the `.xm`
files in `band/mods/` are the master copies.
