# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 17 December 2026.

---

## The focus now: one micro:bit plays a whole tune

### Next

1. [ ] **The tracker on a phone.** Kuro (18 Dec): "not all students have access to a big tablet or laptop, so we
   should try and make it functional as an editor and player at least". First pass done (tabs, short cells: see
   NOTES). Still to do:
   - [ ] Kuro tries it on a real phone.
   - [ ] **An on-screen note pad** (the second pass): with a cell picked, a pad at the bottom: 12 note buttons in
     piano order, octave − / +, instrument − / +, stop (===), clear, and up / down; a tapped note goes in and
     plays, as the keyboard's do. Then a phone can write songs, not just read and play them.
   - [ ] The cursor line still says "play one with the keyboard (Z S X D C...)": on a phone, say "the note pad".
   - [ ] Later, maybe: changing pattern from the Pattern tab (now it's the Song tab's order list); selecting and
     copying blocks by touch.

2. [ ] **The LED strip: what's left.** It works (17 Dec: `strip.py`, the tracker's setting and pretend strip,
   `check_strip.py`, the docs). Still to do:
   - [ ] **The note rainbow flickers on the board** (Kuro, 17 Dec, Deck the Halls: "rainbow is a blick
     flickery"; the meter and the track lights are fine). To look at: it moves on every row, so fast songs shift
     it many times a second; perhaps move it only on a new note of the track it follows, or fade the colours along.
   - [ ] **The M5Stack SK6812 strip at 3V, to be sure** (18 Dec: it shows every colour now, after only red on
     17 Dec; most likely a poor crocodile-clip contact then: see NOTES). Next time it plays a song, watch for red
     only again; if it comes back, re-clip, or try the USB 5V lead (ordered 17 Dec: strip + to USB 5V, strip GND to
     USB GND **and** the micro:bit's GND, data on pin 1; never the 5V to the micro:bit's 3V).
   - [ ] **The stutter with the OLED and the strip together** (Kuro, 17 Dec: "we'll have to come back and look at
     the stuttering"): the sound stuttered and slowed after 2-3 plays of Korobeiniki with the OLED bars and the
     track lights; the lights kept time. Measure on the board (free memory and how late the sound gets, over a few
     plays): both together, then the strip alone. Until then, one extra at a time.
   - [ ] The note rainbow follows the first track playing a note, so a song with drums on track 1 is all red
     (Neon Grid): pick the track it follows, as the beat flash does?
   - [ ] A wiring picture for `single/README.md`, like the speaker's.
   - [ ] Later, to think about: picking each instrument's colour by hand in the tracker (a colour beside each
     instrument, kept in the song: the song format would need it). For now they're made from its number.

3. [ ] **Later: play together: a song for 2 or more boards, kept in step by radio.** Kuro (13 Dec): "we could borrow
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
