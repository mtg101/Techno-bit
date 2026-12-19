# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 19 December 2026.

---

## The focus now: one micro:bit plays a whole tune

### Next

1. [ ] **A Beat maker mode in the tracker: a grid like MakeCode's melody editor.** At the coding club (19 Dec)
   the demo songs worked (headphones on croc clips for the noise of a class), but nobody could make a tune, not
   even the assistants with "Show me", in about 5 minutes. They all know MakeCode's melody block (8 beats x 8
   notes, one note a beat). Kuro: "they'd get it and be able to get a basic song written plus we could show how
   we're not limited to a single note per beat". Agreed (19 Dec):
   - [ ] **A mode on the tracker page** (not a page of its own): everything else stays shared (play, Send,
     Download, Share, the examples).
   - [ ] **16 beats x 8 rows, one note a beat per track, filling a whole 64-row pattern:** a beat is 4 rows;
     a note lasts one beat, an empty beat after a note puts a `===`. Notes between beats need the full tracker:
     a pattern that has some is shown but not changed ("edit this one in the full tracker").
   - [ ] **Opened by a switch at the top, Tracker | Beat maker** (like MakeCode's Editor | Gallery), in the top
     section every tab shares, so on a phone too. It opens the pattern you're on; switching back shows the same
     pattern in the full tracker. A first visit opens in Beat maker; after that the page remembers the last
     mode. A link for the club that always opens it: `.../tracker/?mode=beats` (for a QR code).
   - [ ] **A tab per track: Melody, Harmony, Bass, Drums** (not "Chords": one note a beat can't be a chord; chords
     are the tracks together, which is the point), the same grid on each; the other tracks shown faded behind,
     so you see (and hear) several notes on one beat. Simpler first: notes and drums on the same kind of grid.
   - [ ] **Colours:** the track you're editing coloured by row like MakeCode (purple at the bottom up to red at
     the top); the other tracks small faded dots, one colour per track, matching its tab; a stronger line every
     4th column (4 bars); the playing column lit.
   - [ ] **Each track a ready-made sound** from a set of instruments: no picking in the first 5 minutes.
   - [ ] **Scales to pick** (C pentatonic = C D E G A: no two notes a semitone apart, so nothing clashes; A minor
     = C major's notes from A; A minor pentatonic = C pentatonic's notes from A). The 8 rows, bottom to top:

     | Scale | Melody / Harmony | Bass (an octave lower) |
     |---|---|---|
     | C pentatonic (the default) | C4 D4 E4 G4 A4 C5 D5 E5 | C3 ... E4 |
     | A minor pentatonic | A4 C5 D5 E5 G5 A5 C6 D6 | A3 ... D5 |
     | C major (MakeCode's own rows) | C4 D4 E4 F4 G4 A4 B4 C5 | C3 ... C4 |
     | A minor | A4 B4 C5 D5 E5 F5 G5 A5 | A3 ... A4 |

     Drums, bottom to top: kick, snare, clap, hat, open hat, low tom, high tom, crash (the set's drums).
   - [ ] It writes the real song: switch to the full tracker and see what you made; "add 16 more beats" adds the
     next pattern. Play loops it with a moving column.
   - [ ] Tests in page_tests.js; "Show me" or a hint for it; the docs (tracker/README).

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
