# Techno:bit: the plan

What's next, in order. When a step is done, tick it here and note it in `NOTES.md`, which is the history of what
we decided and why; this file only looks forward.

Last updated: 8 December 2026.

---

## 1. An app or script to make tunes

The next big job. The pieces already exist in `tools/` (check, convert, pretend micro:bit, read/write `.xm`); this
step is about putting them together so making a tune is quick, and maybe so students can do it themselves.

Decide first, before building anything:
- [ ] **Who is it for?** Us (Russell and Claude) making tunes faster, or students making their own, or both?
- [ ] **What does it do?** Ideas, smallest first:
  - one command that runs all three tools in a row (check -> program -> pretend micro:bit) and says what to fix;
  - a web page: a student drops in an `.xm` and gets the checks and the program to paste into MakeCode, with
    nothing to install (it would redo the tools' work in JavaScript);
  - help writing the tune itself (e.g. building the drum and bass tracks around a melody).
- [ ] **Then a plan for the chosen one**, in small steps, before any code.

## 2. NeoPixel strips: a light show for each board

Russell (Dec): "using WS2812 / WS2812B ("NeoPixel") strips. eg each microbit gets a strip of 8 leds, and it acts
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

## Parked (not now)

- Send each radio pattern number twice, in case one is missed.
- The first pattern can start up to ~20 ms late on some boards: fix only if it can be heard.
- Compile on the PC with MakeCode's command-line compiler (`pxt`).
- Keep the G&S Archive's `pp13.mid` in the project as a reference copy (Russell to download it).
