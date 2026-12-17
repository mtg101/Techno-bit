# The Techno:bit song format

**Status: version 2, agreed 12 Dec 2026** (version 2 added instruments that describe their own sound). The player ([../player/main.py](../player/main.py)) plays it, with
most of the effects so far (see [Effects](#effects)). The tracker page comes later.

A Techno:bit song is a text file you can read: it looks like a tracker, with time running down the page, one row
per line and one column per voice. The tracker web page will write it (and turn `.xm` and `.mod` files into it).
For the micro:bit, it's **compiled**: packed into a much smaller file of bytes, `song.bin`, which is what the
player reads (see [The compiled song](#the-compiled-song-songbin)).

## Where the song lives: `song.py`

The song is a file called `song.py`. The song itself is plain text inside a Python string:

```python
# A Techno:bit song: the text between the triple quotes. tools/compile_song.py makes song.bin from it.
SONG = """
TECHNOBIT SONG 2
title Korobeiniki
...
"""
```

Why a `.py` file, when it isn't really Python? Because the micro:bit Python editor
([python.microbit.org](https://python.microbit.org/)) only lets you open `.py` files. It would put a `song.txt` on
the board, but you couldn't read it in the editor. Wrapped like this, you can open the song and read it, and
it's still valid Python.

`song.py` is the master copy: the one you read and change. The micro:bit gets the compiled `song.bin` made from
it (below), because the text is too big to fit beside the player.

## What's in the file

The file is made of lines. Blank lines are ignored, and a line starting with `#` is a comment (a note for people;
the player skips it). Each other line starts with a word that says what it is:

```
TECHNOBIT SONG 2                   the first line, always: this is a Techno:bit song, format version 2
title Korobeiniki                  the song's name
by Kuro's coding club              who made it
message Traditional Russian tune.  a message to show; there can be several message lines
bpm 150                            the tempo, as in .xm files
speed 6                            ticks a row, as in .xm files (together: how long a row lasts)
instrument 01 lead                 an instrument (see below)
  wave square 50
...
order 00 00 01 00                  the patterns, in the order they play
restart 00                         where in the order list to go back to at the end
pattern 00 rows=64
00  E-5 01 ... ...  E-3 02 ... ...  ... .. ... ...  C-4 04 ... ...
...
```

### The version number

The first line is always `TECHNOBIT SONG` and a version number. If the format ever changes in a way an older
player can't follow, the number goes up, and an older player says so instead of playing nonsense.

### Timing

Timing works as in `.xm` files: `bpm` and `speed` together set how long a row lasts. A row lasts
`speed x 2.5 / bpm` seconds, so at `bpm 150` and `speed 6` a row is 6 x 2.5 / 150 = 0.1 seconds (a sixteenth
note, four rows to a beat). That's what all the tests so far played. (`speed` counts "ticks": small steps inside a
row, which effects like slides will use later. `speed 12` makes every row twice as long.)

### Instruments

An instrument says what a voice sounds like: which **wave** it plays, and how its **volume**, **pitch** and
**duty** change while a note plays. Every sound in a song is made this way, drums included: the player has no
sounds built in. (This is how chiptune trackers like FamiTracker work, and the Game Boy's wave channel.)

```
instrument 01 lead
  wave square 50
  volume 64 60 56 52 48 44 40

instrument 04 kick
  wave square
  volume 56 48 40 32 24 16 8 0
  pitch -6 -9 -13 -16 -20 -23 -27 -30
```

`instrument`, a number (01 to 99) and a name (one word, for people) start an instrument; the lines after it
describe it. They're indented here to show they belong to it, but the spaces don't matter. Every instrument needs
a `wave` line; the others are optional.

**The wave:**

| Line | What it is |
|---|---|
| `wave square 50` | A square wave, high for 50% of each cycle (the duty). `wave square 25` or `12` sounds thinner and buzzier. Without a number, 50 |
| `wave triangle` | A triangle wave: soft and round, like a flute or the NES's bass |
| `wave saw` | A sawtooth wave: bright and brassy |
| `wave noise` | Noise: for drums, wind, explosions. On `C-4` and above it's plain hiss; lower notes make it rougher and darker |
| `wave 15 15 13 10 7 4 2 0` | A wave you draw: 2 to 32 numbers from 0 to 15, one cycle of the wave, as on the Game Boy |

**The envelopes:** how something changes while the note plays, **one number a tick** (a row is `speed` ticks:
at `speed 6`, 6 numbers last one row). When the numbers run out, the last one holds for as long as the note
goes on. A `|` before a number marks a **loop**: when the numbers run out, they go round again from there.

| Line | Numbers | What it does |
|---|---|---|
| `volume 64 48 32 16 0` | 0 to 64 | The volume, each tick (64 = the loudest a voice can be). Without it, 64 all the time |
| `pitch 0 0 12 12` | -48 to 48 | Semitones up or down from the note played, each tick (12 = an octave). Without it, the note as played |
| `duty 50 25 12` | 1 to 99 | For `wave square`: the duty, each tick. Without it, the duty on the `wave` line |

So:

- `volume 64 60 56 52 48 44 40` fades a little each tick, then holds at 40.
- `volume 40 30 20 10 0` is a short blip: silent after 4 ticks.
- `pitch | 0 0 12 12` jumps up an octave and back, round and round, as long as the note plays.
- `pitch -6 -9 -13 -16 -20 -23 -27 -30` drops more than two octaves in 8 ticks: a kick drum's "boom".

The volume column (`v32`) and the `C` and `A` effects still work: they set the voice's volume, and the
instrument's volume envelope is a share of that (both at 64 = full).

Why 64: a voice at 64 is the loudest that still leaves room for the other three: four voices
all at 64 add up to just under the most the speaker can take.

### The order list

```
order 00 00 01 00
```

The patterns, in the order they play: here pattern 00 twice, then 01, then 00 again. A pattern can be used as
many times as you like, so a song with a repeating chorus stays small.

```
restart 00
```

When the song reaches the end of the order list, it goes back to this position in it and plays on from there,
as `.xm` files do. `restart 00` means "from the start".

### Patterns

```
pattern 00 rows=64
00  E-5 01 ... ...  E-3 02 ... ...  ... .. ... ...  C-4 04 ... ...
01  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
02  ... .. v32 ...  E-4 .. ... ...  G-4 03 ... ...  C-4 06 ... ...
```

`pattern`, its number and how many rows it has start a pattern; its rows follow. As in `.xm` files, each
pattern has its own number of rows, from 1 to 256; 64 is usual, and a short fill might have 16. Every row is
written out, as a tracker shows it. Each row starts with its row number (from 00), then one cell for each of
the 4 voices, left to right.

A cell has four parts, as in `.xm` files: a **note**, an **instrument**, a **volume** and an **effect**. Every
part is always written, with dots when it's empty:

| Part | Examples | Means |
|---|---|---|
| Note | `E-5`, `C#5` | Play this note (a sharp is written `#`). Notes go from `C-0` to `B-7`, as in `.xm` files (the speaker can't really play octaves 0-2, but they're allowed) |
| | `===` | Stop: this voice goes silent |
| | `...` | Nothing new: whatever this voice is playing carries on |
| Instrument | `01` | Play the note with instrument 01 |
| | `..` | The same instrument as this voice's last note |
| Volume | `v48` | Set this voice's volume, from `v00` (silent) to `v64` (the instrument's full volume) |
| | `...` | No change |
| Effect | `A04` | An effect: one character for which effect, then two for how much (see below) |
| | `...` | No effect |

So `E-5 01 ... ...` plays E5 with instrument 01, and `... .. v32 ...` turns whatever's playing down to half.

A drum is an instrument like any other, so it's played with a note: our songs play drums on `C-4`. The note
matters: a kick played lower booms lower.

The spaces are only there to line things up for people: the player only needs at least one space between the
parts.

### Effects

Effects are written as in `.xm` files: a character for which effect, then two hex digits (0-9 and A-F) for how
much. Each one does what it does in `.xm` files. The player plays some of them already; the others are read, and
played later, so songs written now will keep working:

| Code | Effect | Example | Played yet? |
|---|---|---|---|
| `0xy` | Arpeggio: tick by tick, the note, then x semitones up, then y up, round and round (a chiptune chord). `0C0` jumps an octave | `047`: a major chord | Yes |
| `1xx` | Slide the pitch up | `110` | Not yet |
| `2xx` | Slide the pitch down | `210` | Not yet |
| `3xx` | Slide to the note in this cell | `308` | Not yet |
| `Axy` | Volume slide: x up or y down on each tick after the row's first. `A00` repeats the voice's last slide | `A04`: fade down | Yes |
| `Bxx` | After this row, jump to position xx in the order list | `B00` | Yes |
| `Cxx` | Set the volume. The amount is hex, as in `.xm`: `C40` is full (64), `C20` is half | `C20` | Yes |
| `Dxx` | End this pattern after this row; start the next one at row xx. Here, as in `.xm`, the digits are read as an ordinary number: `D10` is row 10 | `D00` | Yes |
| `ECx` | Cut the note after x ticks (its volume goes to 0). `EC0` cuts it at once | `EC3` | Yes |
| `EDx` | Start the note x ticks late. If x is as many ticks as a row has, or more, the note doesn't play | `ED2` | Yes |
| `Fxx` | Set the speed (under 20 hex: ticks a row) or the bpm (20 hex and over). It acts on this row straight away and stays until changed | `F06`, `F96` | Yes |

"Ticks" are the small steps inside a row: `speed 6` means 6 ticks a row.

## An example: the tune from test 6

Lead, bass, harmony stabs and drums: the 4 bars of Korobeiniki that test 6 played, as one pattern played twice.

```
TECHNOBIT SONG 2
title Korobeiniki
message A traditional Russian tune.
bpm 150
speed 6

instrument 01 lead
  wave square 50
instrument 02 bass
  wave square 50
instrument 03 stab
  wave square 50
  volume 40
instrument 04 kick
  wave square 50
  volume 56 48 40 32 24 16 8 0
  pitch -6 -9 -13 -16 -20 -23 -27 -30
instrument 05 snare
  wave noise
  volume 56 39 25 14 6 2 0
instrument 06 hat
  wave noise
  volume 56 19 2 0


order 00 00
restart 00

pattern 00 rows=64
# row lead            bass            harmony         drums
00  E-5 01 ... ...  E-3 02 ... ...  ... .. ... ...  C-4 04 ... ...
01  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
02  ... .. ... ...  E-4 .. ... ...  G-4 03 ... ...  C-4 06 ... ...
03  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
04  B-4 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
05  === .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
06  C-5 .. ... ...  E-4 .. ... ...  G-4 .. ... ...  C-4 06 ... ...
07  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
08  D-5 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
09  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
10  ... .. ... ...  E-4 .. ... ...  G-4 .. ... ...  C-4 06 ... ...
11  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
12  C-5 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
13  === .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
14  B-4 .. ... ...  E-4 .. ... ...  G-4 .. ... ...  C-4 06 ... ...
15  === .. ... ...  === .. ... ...  === .. ... ...  C-4 .. ... ...
16  A-4 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
17  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
18  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
19  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
20  A-4 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
21  === .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
22  C-5 .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
23  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
24  E-5 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
25  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
26  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
27  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
28  D-5 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
29  === .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
30  C-5 .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
31  === .. ... ...  === .. ... ...  === .. ... ...  C-4 .. ... ...
32  B-4 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
33  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
34  ... .. ... ...  E-4 .. ... ...  G#4 .. ... ...  C-4 06 ... ...
35  ... .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
36  ... .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
37  === .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
38  C-5 .. ... ...  E-4 .. ... ...  G#4 .. ... ...  C-4 06 ... ...
39  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
40  D-5 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
41  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
42  ... .. ... ...  E-4 .. ... ...  G#4 .. ... ...  C-4 06 ... ...
43  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
44  E-5 .. ... ...  E-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
45  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
46  ... .. ... ...  E-4 .. ... ...  G#4 .. ... ...  C-4 06 ... ...
47  === .. ... ...  === .. ... ...  === .. ... ...  C-4 .. ... ...
48  C-5 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
49  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
50  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
51  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
52  A-4 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
53  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
54  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
55  === .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
56  A-4 .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 04 ... ...
57  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
58  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
59  ... .. ... ...  === .. ... ...  === .. ... ...  ... .. ... ...
60  ... .. ... ...  A-3 .. ... ...  ... .. ... ...  C-4 05 ... ...
61  ... .. ... ...  === .. ... ...  ... .. ... ...  ... .. ... ...
62  ... .. ... ...  A-4 .. ... ...  E-4 .. ... ...  C-4 06 ... ...
63  === .. ... ...  === .. ... ...  === .. ... ...  C-4 .. ... ...
```

## The compiled song: `song.bin`

The micro:bit has about 20 KB for all its files, and the player takes about 11 KB of it. A 64-row pattern written
out as text is about 4.4 KB, so only one or two would fit. So the song is **compiled**: packed into bytes, the way
`.xm` files pack their patterns. A 64-row pattern becomes about 0.5 KB, and a whole song fits. Reusing a pattern
in the order list costs one byte.

[../tools/compile_song.py](../tools/compile_song.py) does it, from the `single/` folder:

```
python tools/compile_song.py                  player/song.py -> player/song.bin
python tools/compile_song.py my_song.py       my_song.py -> my_song.bin
```

It checks the song as it goes, so a mistake gets an error with its line number on the PC (for example
`song.py, line 22: 'H-5' isn't a note`) rather than a crash on the micro:bit. Change `song.py`, then compile it
again. (The tracker page will do this itself when it saves a song.)

What's in `song.bin`, byte by byte (a "byte" is a number from 0 to 255):

| Bytes | What |
|---|---|
| 6 | `TBSONG`: this is a compiled Techno:bit song |
| 1 | the version of this packed form (2); a player too old for it says so |
| 1 each | `bpm`, `speed`, `restart` |
| 1, then that many | how long the order list is, then the pattern numbers in it |
| text | the title, then who it's `by`. Each piece of text is a byte for how long it is, then its letters |
| 1, then text each | how many `message` lines, then each line |
| 1, then each | how many instruments, then each one as below |
| 1, then each | how many patterns, then each one: its number, its number of rows less 1 (so 256 fits in a byte), then every cell, row by row, voice by voice |

Each **instrument** is its number; its wave (0 square, 1 triangle, 2 saw, 3 noise, 4 drawn), then for a square
its duty, or for a drawn wave how many points and the points; then its three envelopes, in the order volume,
pitch, duty. Each envelope is how many numbers (0 if the instrument doesn't have it), where its loop starts (255
for no loop), then the numbers. A pitch is packed as the pitch plus 64, so it's never below 0: `-6` is 58.

Each cell starts with a byte of **flags** saying which of its four parts follow; an empty cell is just that byte,
0. Add up: 1 = a note, 2 = an instrument, 4 = a volume, 8 = an effect. So a cell with a note and an instrument
is `3`, then the note's code, then the instrument's number. The parts, when they're there:

| Part | Bytes | What |
|---|---|---|
| Note | 1 | 1 to 96 for the notes `C-0` to `B-7` (`C-4` is 49), 97 for `===` |
| Instrument | 1 | its number, 1 to 99 |
| Volume | 1 | 0 to 64 |
| Effect | 2 | which effect: its character's value plus 1 (`0` is 1 ... `F` is 16); then its two hex digits as one number (`A04` is 11, 4; `EC3` is 15, 195) |

The example above is 5,105 bytes as text and 587 bytes compiled.

## Decided (12 Dec 2026)

- **Symbols as in `.xm` files** (as OpenMPT shows them): `...` for "nothing new", `===` for "stop".
- **Row numbers** at the start of every row.
- **Volume 0-64**, as in `.xm` files.
- **Follow what `.xm` files do in most cases** (Kuro): each pattern has its own number of rows (1-256, usually
  64), every row written out like a tracker; timing by `bpm` and `speed`; a `restart` position; notes C-0 to
  B-7. One difference: instruments go up to 99 (not 128), so the instrument column stays two characters.
- **The full `.xm` cell:** note, instrument, volume, effect (Kuro: "we want effects and stuff"). The player
  plays them a few at a time (see [Effects](#effects)); the format has room for them all now.
- **Instruments describe their own sound** (version 2; Kuro: "we want the song to be able to define its own
  instruments, just like tracker files"): a wave, and envelopes of **one number a tick** (Kuro: "keep simple and
  our pages tracker will work with it"); pitch in whole semitones ("semitones it is"); drawn waves of up to 32
  numbers from 0 to 15, as on the Game Boy ("sounds cool"); `===` still stops a note at once (a "let go" part
  of an envelope could come later).
- **Compiled for the micro:bit** (Kuro: "Maybe we 'compile' our text file song into something more compact?"):
  the text stays the master copy; the board gets `song.bin`, about a tenth of the size.
