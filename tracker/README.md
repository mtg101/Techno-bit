# The Techno:bit tracker

A web page for writing songs for [Techno:bit single](../single/): one micro:bit V2 playing a whole 4-track tune.
It works like the classic trackers (ProTracker, FastTracker): tracks side by side, rows running down the page,
notes typed on the computer keyboard as if it were a piano, patterns and an order list. Its instruments are
made from waves, not recordings, because that's what a micro:bit can play.

**To use it:** open **[https://mtg101.github.io/Techno-bit/tracker/](https://mtg101.github.io/Techno-bit/tracker/)** in a browser (Chrome, Edge or Firefox). Nothing to
install. Or open [index.html](index.html) from a copy of this project: it works straight from the disk. Your song
is kept in the browser between visits, but save it as a file too. The first time you open the page (or if the song
kept is still empty), it opens Korobeiniki, ready to play: press **▶ Song**. **New** starts an empty song.

**Examples** (top of the page) opens a song to play and take apart: five 64-row tracks in old-school styles
(Korobeiniki, Canon, Neon Grid, Pixel Quest, Starfield). They're the songs in [single/songs/](../single/songs/). A link can open one: `index.html?example=0` opens the
first (1, 2... the others, in the menu's order).

## What's on the page

- **The pattern** (the middle): 4 tracks. Each cell is a note, an instrument, a volume and an effect, like
  `C-4 01 v48 A04`. Click a cell, then type: the bottom row of letters (Z S X D C V...) is a piano keyboard, the
  row above it the octave up; `1` is `===` (stop). The full list of keys and effects is under **Keys and effects**
  at the bottom of the page, and the line above it explains whatever the cursor is on.
- **The order list** (left): which pattern plays when. Repeat a pattern, make a new one, copy one.
- **The instruments** (right): pick one to change it: its wave (square, triangle, saw, noise, or one you draw)
  and its envelopes (volume, pitch and duty, one number a tick). The note buttons play it.
- **Sets of instruments** (right, below): ready-made drum kits, melody and bass sounds, the band's sounds and
  game sounds. Try them, add one or the whole set.
- **Play**: the whole song, the pattern (round and round), or from the cursor. The sound is the micro:bit's:
  the page plays the song with a copy of the player, sample for sample the same (only the noise is different
  random numbers).
- **The meter** (top right): how big the compiled song is, how much of the micro:bit's file space the player and
  song take, and whether the board has the memory to play it.

## Putting a song on the micro:bit

1. **Save song.bin** and **Save player** (`main.py`).
2. In the [micro:bit Python editor](https://python.microbit.org/), open `main.py`, add `song.bin` to the
   project, and **Send to micro:bit**.

**Save song.py** saves the song as text (the [song format](../single/docs/song_format.md)): that's the copy to
keep, and **Open** reads it back.

## How it's made

Plain HTML and JavaScript, no libraries:

| File | What it does |
|---|---|
| [index.html](index.html), [style.css](style.css) | The page and its look |
| [song.js](song.js) | The song format: reads and checks a `song.py`, writes one, and compiles `song.bin`. A copy of [compile_song.py](../single/tools/compile_song.py), checked to make the same bytes |
| [player.js](player.js) | The player's sound: a copy of [main.py](../single/player/main.py)'s mixing, ticks and effects, checked against it sample for sample |
| [sets.js](sets.js) | The sets of instruments, written in the song format |
| [tracker.js](tracker.js) | The page: the grid, the keys, the panels, playing and saving |
| [board_player.js](board_player.js) | The player for the micro:bit, for **Save player**. Made by [make_editor_copy.py](../single/tools/make_editor_copy.py): don't change it here |
| [examples.js](examples.js) | The songs in [single/songs/](../single/songs/), for the **Examples** menu. Also made by make_editor_copy.py |
