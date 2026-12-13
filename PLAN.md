# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 13 December 2026.

---

## The focus now: one micro:bit plays a whole tune

### Next

1. [ ] **An OLED screen showing the song as it plays (optional).** Kuro (13 Dec): "add the option to support
   having an oled display things as a tune plays - this will be optional as obviously it'll take up space ...
   both web tracker and local upython builds will support the option - and we'll need a few different fx".
   The same two-colour SSD1306 (128x64, I2C on pins 19/20, address 0x3C) as the breadboard project.
   - [x] Board test: how much screen fits beside the sound (NOTES, 13 Dec): send it from the main program while
     `audio.play(..., wait=False)` plays, 32 bytes at a time: ~16 KB/s.
   - [x] Listening test: Kuro hears no difference with the screen streaming (NOTES, 13 Dec).
   - [x] Step 1, the player (NOTES, 13 Dec): the song plays with `wait=False`, the main loop waits (and will
     draw), `now`/`voice_note`/`voice_level` share what's playing, `oled.start()` if `oled.py` is there.
   - [x] Step 2: `oled.py`, the yellow strip and the tracker view (NOTES, 13 Dec). To come back to: the
     player's own garbage (a memoryview slice a voice a frame). (Local builds: the tracker's Save player, with the
     OLED on, saves the shortened `main.py` and `oled.py`: only those fit beside a song.)
   - [x] Step 3: level bars, the beat flash, the logo switching; only the chosen effects go on the board
     (NOTES, 13 Dec).
   - [x] Steps 4 and 5: the tracker's OLED option and pretend screen (`tools/check_oled.py`), the docs (NOTES,
     13 Dec).
   - [ ] Kuro checks it all: the page's OLED panel, a song with the screen on the board.
   - The first effects, as planned: the tracker view (hardware scroll: one line of text a row), level bars
     per track, flash on the beat; the title and pattern/row in the yellow strip. The tracker: an OLED option
     (which effects go on the board), a pretend screen beside the grid, the meter counting its space.
   - [ ] Then: falling notes, each voice's wave, maybe an oscilloscope.
2. [ ] **Share: try it with a real phone** (NOTES, 13 Dec). Push, then on the live tracker: Share… with a big song
   (Canon), scan the screen with a phone, Play on the phone, send the link on, open it on a computer. If phones
   struggle with the code: split a big song over two codes.

- **OLED screen:** the tracker rows scrolling past, the song's name and pattern number, a little oscilloscope
  of the sound wave, the message from the song file.

Kuro (10 Dec): "possible extras for the single version: if it's hooked up to OLED or LED strips, we can use
those for fx". The breadboard project (`C:\Code\microbit\first_microbit_breadboard`) already has both working in
MicroPython (`micropython/strips.py`, `micropython/oled.py`), so there's code to start from.

**Things to find out first (only once the sound works: the sound comes first):**
- [ ] **Does it upset the sound?** The player has to hand the speaker a new 32-sample frame every 4 ms. Sending
      colours to a strip pauses everything for a moment (about 0.03 ms per LED, so 0.25 ms for 8). A whole OLED
      screen over I2C takes much longer (1 KB of pixels: tens of milliseconds), so it would have to be sent a bit
      at a time between frames, or only the part that changed. To measure on a board.
- [ ] **Memory:** the OLED needs a 1 KB copy of its screen, out of the same memory the sound cache uses.
- [ ] **Pins:** the OLED has to go on pins 19 and 20 (MicroPython v2.1.2 ignores other I2C pins: the
      breadboard's gotcha). Strips on pins 1 and 8, as on the breadboard; not pin 0, which carries the sound.
- [ ] **No OLED or strip plugged in:** the board must play exactly the same without them.

