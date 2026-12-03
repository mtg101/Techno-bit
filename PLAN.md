# Techno:bit: the plan

What's next, in order. When a step is done, tick it here and note it in `NOTES.md`, which is the history of what
we decided and why; this file only looks forward.

Last updated: 3 December 2026.

---

## 1. Finish song 7: Arirang, K-pop style

`mods/arirang.xm` is written and passes every check (`check_tune.py`: no problems, no warnings; it converts and
passes the pretend micro:bit). What it's meant to sound like is in `NOTES.md` under "Song 7".

- [ ] **Listen to it in OpenMPT** (there's no record that this happened). Also listen with tracks 5-8 muted: the
      first 4 tracks must make the whole tune on their own. Changes go into the `.xm`, then the checks again.
- [ ] **Make its program:** `python tools/xm_to_program.py mods/arirang.xm` (writes `programs/arirang.py`),
      then `python tools/mock_microbit.py programs/arirang.py mods/arirang.xm`. (Claude)
- [ ] **MakeCode project and hex:** paste `programs/arirang.py` into a new MakeCode project, switch to Blocks, share it,
      download the hex into `hex/`. (Russell)
- [ ] **Docs:** its row in the README's tune table, its pattern table in `docs/tracker_format.md`, and "six" ->
      "seven" wherever the docs count the tunes or programs. (Claude)
- [ ] **Try it on the boards.**

## 2. Test on the real boards

All of these have only been checked on the pretend micro:bit.

- [ ] The 8-track Canon and Ode to Joy, each with 4 boards and with 8 boards + a conductor, and B on one track.
- [ ] Midnight Diner: is the second bass (track 5) loud enough?
- [ ] Manic Miner: does the noise loading sound like a Spectrum on the real speaker?
- [ ] Sound balance: any sound too quiet, too loud or wrong? (The bass is likely to be the quietest part.)
- [ ] Radio band 24 in a busy room: do boards drop out?
- [ ] MakeCode on a student laptop: are Blocks fast enough with about 4,000 blocks?

## 3. An app or script to make tunes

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

## Parked (not now)

- Send each radio pattern number twice, in case one is missed.
- The first pattern can start up to ~20 ms late on some boards: fix only if it can be heard.
- Compile on the PC with MakeCode's command-line compiler (`pxt`).
- Keep the G&S Archive's `pp13.mid` in the project as a reference copy (Russell to download it).
