# Techno:bit: the plan

What's still to do, in order: only plans, nothing finished. When a step is done, take it off here and note it in
`NOTES.md`, which is the history of what we did, decided and why.

Last updated: 13 December 2026.

---

## The focus now: one micro:bit plays a whole tune

### Next

Nothing planned right now: the OLED screen is done (NOTES, 13 Dec). Kuro adds new ideas here.

### Ideas, not planned yet

- **LED strips** (Kuro, 10 Dec: "possible extras for the single version: if it's hooked up to OLED or LED strips,
  we can use those for fx"). The breadboard project (`C:\Code\microbit\first_microbit_breadboard`) has strips
  working in MicroPython (`micropython/strips.py`). Strips on pins 1 and 8, as on the breadboard; not pin 0, which
  carries the sound. Sending colours pauses everything for a moment (about 0.03 ms per LED, 0.25 ms for 8): to
  measure beside the sound, as the OLED's board test did.
- **The player's own garbage:** a memoryview slice a voice a frame; it cleans up about once a second without a
  screen. Making less would leave more room and fewer pauses.
