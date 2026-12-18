# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 17 December 2026.

---

## The focus now: one micro:bit plays a whole tune

### Next

1. [ ] **Tests that protect the tracker and the player.** Kuro (18 Dec): "I think it's time we added tests to
   this project - both web tracker and player are now pretty useful, so let's protect them with tests". Planned
   with Kuro (18 Dec). What we have: four checks in `single/tools/` (`check_tracker.py` 20 s, `check_oled.py` 23 s,
   `check_strip.py` 12 s, `check_import.py` 1 s) and `make_editor_copy.py --check`, run by hand. They compare the
   page's JavaScript with the Python: if both change the same way (the player's sound changed by accident), nothing
   notices. The page tests so far only lived in Claude's scratch folder. The plan, in order (hand over after each
   step for Kuro to check):

   - [ ] **1. A `tests/` folder and one command:** `python tests/run_tests.py` runs everything and says PASS or
     FAIL for each, what went wrong, and a summary at the end (2-3 minutes in all; `--quick` skips the slow ones).
   - [ ] **2. The checks we have,** called by the runner, kept as they are.
   - [ ] **3. Every song:** the examples (`single/player/song.py`, the 11 in `single/songs/`), the imports (the
     band's 6 `.xm`; the 4 CityXen `.mod` in `tracker/mods/`, not tested at all yet; `check_import.py`'s hand-made
     test files). For each: it **compiles**, in Python and in the page's JavaScript, to the same bytes; **it fits**
     (the meter says "fits" for files and memory); its **sound is saved**: a fingerprint of every sample the player
     makes, kept in a file, so a sound that changes when it shouldn't fails and names the song. When we change the
     sound on purpose, `run_tests.py --update` saves the new fingerprints (the diff shows which songs changed).
   - [ ] **4. Compiler tests:** deliberately broken songs (a bad note, a missing instrument, a pattern too long...)
     each give the right error on the right line: students see those messages.
   - [ ] **5. Page tests** in headless Chrome (muted, nothing to install): it loads with no errors; every example
     plays; typing notes, undo / redo, the number boxes; save then open, and Share's link, give back the same
     song; the .hex holds the right files (and the extras when on); the OLED and strip settings, one at a time;
     the phone tabs and the note pad; "Show me" runs to the end. A screenshot saved on a failure.
   - [ ] **6. The band, kept safe while parked:** `check_tune` finds no problems in any tune; `xm_to_program`
     still makes each program byte for byte; the pretend micro:bit run matches.
   - [ ] **7. On every push: GitHub Actions** runs the same command on GitHub's machines (free for a public repo;
     Python, Node.js and Chrome are there): a ✓ or ✗ beside each commit, a badge on the README, failure
     screenshots to download.
   - [ ] **8. The rules, in CLAUDE.md:** run the tests before handing over; a new feature comes with a test; a bug
     fix comes with a test that would have caught it. Docs: how to run them (`single/README.md`,
     `tracker/README.md`).

   **What tests can't cover:** the real board (timing, the sound out loud, the OLED screen and the strip) still
   needs Kuro and a micro:bit; so does Send to micro:bit over USB.

2. [ ] **The LED strip: what's left.** It works on the board, every effect (17-18 Dec: `strip.py`, the tracker's
   setting and pretend strip, `check_strip.py`, the docs; one extra at a time: the OLED or the strip). Still to do:
   - [ ] The note rainbow follows the first track playing a note, so a song with drums on track 1 is all red
     (Neon Grid): pick the track it follows, as the beat flash does?
   - [ ] A wiring picture for `single/README.md`, like the speaker's.
   - [ ] Later, to think about: picking each instrument's colour by hand in the tracker (a colour beside each
     instrument, kept in the song: the song format would need it). For now they're made from its number.

3. [ ] **Later: the tracker on a phone, selecting and copying blocks by touch.** Kuro (18 Dec): "select/copy blocks
   can go later in like stage 4". (A phone can read, play and write songs now: tabs, short cells, the note pad.)

4. [ ] **Later: play together: a song for 2 or more boards, kept in step by radio.** Kuro (13 Dec): "we could borrow
   from the band idea - radio controlled multiple devices playing - but because each device has 4 tracks just
   doing it with a friend works with 2 of them, more is just a bonus".

   **The idea:** a song can have up to **16 tracks, in 4 parts of 4** (part 1 = tracks 1-4, part 2 = 5-8, ...),
   for up to 4 boards. As in the band, **part 1 is the whole tune** and the rest are extras: one board plays the
   song as it does now, two make it fuller, more is a bonus. **Each extra board chooses:** an extra part (fuller),
   or a part another board plays too (louder). One board leads: its A and B work as now, and it tells the others
   by radio where it is; the others follow and only play.

   **Kuro's answers (13 Dec):** "extra boards can choose - either extra tracks or the same to make things louder";
   "max 16 tracks, for 4 boards"; "radio group is seleceted in code / web tracker"; "oled - yes each board can
   have or not have oled so we need to support that".

   **How it might work** (each step to try before the next):
   - **Each board gets an ordinary 4-track song.bin: the part it plays,** plus two settings: lead or follow, and
     the radio group. The tracker makes the part (the same order list, speed and jumps for every part), so the
     player hardly changes, and a board's memory and files only hold its part. (A whole 16-track song wouldn't
     fit a board's files: about 4 times a 4-track one's, beside a song's ~12 KB.)
   - **Choosing:** in the tracker, before Send / Download .hex: which part (1-4), lead or follow, the radio group,
     and the OLED (on or off, which effect) as now: so every board can be different. Two boards on the same part
     play the same tracks: louder.
   - **The radio group:** a setting at the top of `main.py` for local builds, and in the tracker (kept with the
     page's settings). Boards only hear their own group, so two groups of friends in one room don't clash.
   - **Keeping in step:** the leader sends a message at each pattern (its place in the order list), as the band's
     conductor does; a follower that's off jumps to it, and one that joins late starts there. Between messages
     each board keeps time with its own clock (frames counted). To measure: how far two boards drift in a pattern,
     and how late a message arrives. The leader's B (stop) stops everyone.
   - **The tracker:** up to 16 tracks: a part's 4 tracks on screen at a time (a "Part 1 2 3 4" switch above the
     grid), ▶ plays every part together (mute and solo per track as now); the meter counts the part being sent
     (or the biggest).
   - **Examples:** the band's tunes already have 8 tracks (tracks 1-4 the tune, 5-8 the extras), so
     `tools/band_to_song.py` can make 2-part songs of all six.

   **Steps:**
   - [ ] Board test (two boards): radio on beside the sound (memory, timing: does receiving upset the frames?),
     how late a message arrives, how far two boards drift apart in a pattern; with an OLED on one. Then a
     listening test: two boards playing in step.
   - [ ] The song format: up to 16 tracks (version 3), each part compiled to its own song.bin
     (`compile_song.py`, `song.js` the same).
   - [ ] The player: radio (group set at the top), lead or follow, jump to the leader's place; still plays alone
     exactly as now.
   - [ ] The tracker: 16 tracks in 4 parts, playing them all, the send settings (part, lead/follow, group, OLED).
   - [ ] The OLED with parts: each board's screen shows its own part (its 4 tracks).
   - [ ] Examples (the band's six tunes as 2-part songs), docs.

   **Decided:** a board's part and settings are chosen **in the tracker only** (Kuro: "tracker only"): every
   board holds just its own part, so songs keep their room.
