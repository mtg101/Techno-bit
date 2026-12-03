# Techno:bit: notes for Claude

Techno:bit is a chiptune/techno demo for a student coding club. Up to 9 BBC micro:bit V2s play one tune together:
one **conductor** (track 0) broadcasts pattern numbers by radio and plays a metronome, and up to 8 **players** each
play one track through the built-in speaker. Tunes are written as `.xm` tracker files (OpenMPT) and turned into
MakeCode Python that must stay **Blocks-compatible**, because students read and change it in MakeCode Blocks.

The owner is Russell. He wants to **understand everything** and be able to explain it to students, so:
go slowly, explain what you're doing and why in plain words, and avoid big unexplained code drops.

The full history of decisions is in `NOTES.md`. Read its **Summary** section at the start of a session:
it says what's live, what's pending and what's left to do.

---

## Layout

```
README.md                  the front page = the guide for students (what it is, the tunes, how to play, how it works)
korobeiniki.py canon.py ode_to_joy.py midnight_diner.py manic_miner.py major_general.py   one program per tune
hex/                       the same programs, ready to flash (MakeCode's download names: microbit-TB-<project>.hex)
mods/                      the tunes as .xm files (the master copy of each tune)
docs/tracker_format.md     the tracker format: cells, notes, sounds, tracks, LEDs, radio, a pattern table per tune
tools/                     Python tools for making tunes (see tools/README.md): xm.py, check_tune.py,
                           xm_to_program.py, mock_microbit.py
media/                     the demo video
CLAUDE.md, NOTES.md        for working on the project with Claude: these instructions, and our running notes
_to_delete/                (not part of the project) things Claude has moved out, for Russell to delete by hand
```

The path on Russell's PC is `C:\Code\microbit\Techno;bit` (note the semicolon). GitHub: `mtg101/Techno-bit`.

## How we work (agreed: keep to this)

- **Work directly in the project.** (Until Dec 2026 changes were drafted in a `planning/` folder and "promoted";
  that's gone. Git is the safety net now.) Make the change, check it, then tell Russell what changed and why.
- **Russell reviews and commits** in VS Code (with **Stage All**, so moves show as renames). Don't commit or push
  unless he asks. When he asks, suggest a commit message.
- **Never delete files or folders yourself.** Move them into `_to_delete/` at the top level (make it if needed);
  Russell deletes them by hand. Don't stage or commit `_to_delete/`.
- **No `old/` folders or `_old` copies:** git keeps the history.
- **Explain as you go.** Russell wants to understand every change well enough to explain it to students: say what
  you're about to do, do it in small steps, and say what changed. For big or risky changes (the tracker code, all
  the tunes at once, the radio), say the plan first.
- **Check before handing over** (see "Checks" below): run the tools, check every link in the docs still works.
- **Keep `NOTES.md` up to date** as you go: what was decided, Russell's words (quoted), what was checked, what's
  next. Keep its Summary current. The student-facing docs (README.md, docs/, tools/README.md) must always match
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

## The tracker format (details in docs/tracker_format.md)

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

Use the tools (plain Python 3, nothing to install; run from the project folder):

```
python tools/check_tune.py mods/x.xm                      # the rules: problems and warnings
python tools/xm_to_program.py mods/x.xm --out x.py         # .xm -> program (tracker code from korobeiniki.py;
                                                           #   --base manic_miner.py for the noise sounds)
python tools/mock_microbit.py x.py mods/x.xm               # runs it on a pretend micro:bit, checks it matches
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

Russell makes the MakeCode projects (paste the program into Python, switch to Blocks) and downloads the hexes.

**Copyright:** only out-of-copyright melodies (UK rule: composer dead 70+ years; traditional tunes are fine), and
only the melody, never someone's recording or arrangement. Copyright covers tunes, not styles, so "in the style
of" is fine. Credit sources. The Modern Major-General's notes came from the Gilbert and Sullivan Archive
(gsarchive.net, CC BY-SA 4.0), credited in the README. **flutetunes.com's terms forbid copying or deriving works:
don't use it.** Tried and dropped: Bella Ciao (three times), Toccata, a "real" Spectrum loading, the Mountain King
and Drunken Sailor candidates.

## Where things stand (Dec 2026)

- **In progress:** `mods/arirang.xm`, song 7, Arirang in K-pop style ("Oppa Arirang style"). It passes
  `check_tune.py` and the whole pipeline. It needs Russell's listen, then its program (`arirang.py`, from
  `xm_to_program.py`), a MakeCode project, a hex, and its row in the README and pattern table in the tracker doc.
  Until then it isn't listed in the README.
- **Next big job: an app/script to automate tune-making,** building on `tools/` (rebuilt Dec 2026: checker,
  converter, pretend micro:bit, `.xm` toolkit). The one-off scripts that generated each tune's `.xm` were not kept:
  the `.xm` files in `mods/` are the master copies. Ideas: a web page converter so students can do it themselves.
- **Still to test on the real boards:** the 8-track Canon and Ode to Joy, Midnight Diner's second bass, Manic
  Miner's noise loading, MakeCode speed on a student laptop, sound balance, radio band 24.
- **Optional:** keep the G&S Archive's `pp13.mid` as a reference copy (Russell to download it; a browser can't
  save into the repo).
- Parked: sending radio numbers twice; compiling on the PC with MakeCode's command-line compiler (`pxt`).
