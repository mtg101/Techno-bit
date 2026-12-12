# The Techno:bit song format

**Status: version 1, agreed 12 Dec 2026.** The player ([../player/main.py](../player/main.py)) reads it and
plays everything but the effects (they're read, and played in a later version). The tracker page comes later.

A Techno:bit song is a text file you can read: it looks like a tracker, with time running down the page, one row
per line and one column per voice. The tracker web page will write it (and turn `.xm` and `.mod` files into it),
and the micro:bit player reads it.

## Where the song lives: `song.py`

The song goes on the micro:bit next to the player, as a file called `song.py`. The song itself is plain text inside
a Python string:

```python
# A Techno:bit song. The player reads the text between the triple quotes.
SONG = """
TECHNOBIT SONG 1
title Korobeiniki
...
"""
```

Why a `.py` file, when it isn't really Python? Because the micro:bit Python editor
([python.microbit.org](https://python.microbit.org/)) only lets you open `.py` files. It would put a `song.txt` on
the board, but you couldn't read it in the editor. Wrapped like this, you can open the song and read it, and
it's still valid Python.

The player doesn't `import` the song (that would load the whole text into memory at once). It opens the file and
reads it line by line, turning each pattern into small lists of numbers as it goes.

## What's in the file

The file is made of lines. Blank lines are ignored, and a line starting with `#` is a comment (a note for people;
the player skips it). Each other line starts with a word that says what it is:

```
TECHNOBIT SONG 1                   the first line, always: this is a Techno:bit song, format version 1
title Korobeiniki                  the song's name
by Kuro's coding club              who made it
message Traditional Russian tune.  a message to show; there can be several message lines
bpm 150                            the tempo, as in .xm files
speed 6                            ticks a row, as in .xm files (together: how long a row lasts)
instrument 01 lead square volume=64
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

```
instrument 01 lead  square volume=64
instrument 02 bass  square volume=64
instrument 03 stab  square volume=40 duty=25
instrument 04 kick  kick   volume=56
instrument 05 snare snare  volume=56
instrument 06 hat   hat    volume=56
```

Each instrument has a number (01 to 99), a name (one word, for people), a sound, and settings written as
`name=value`. New settings can be added later without changing the rest of the format.

| Sound | What it is | Settings |
|---|---|---|
| `square` | A square wave, as in all the tests | `volume` (0-64), `duty`: how much of each cycle is high, in % (50 = a plain square) |
| `kick` | A drum: a square wave whose pitch falls fast as it fades | `volume` |
| `snare` | A drum: a short burst of fading noise | `volume` |
| `hat` | A drum: a very short burst of fading noise | `volume` |

Later (not in version 1): `triangle`, `saw`, `noise`, waves you draw yourself, and envelopes (how the volume or
pitch changes while a note plays).

`volume=64` is the loudest a voice can be while still leaving room for the other three: four voices all at 64
add up to just under the most the speaker can take.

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

A drum is played with a note too, normally `C-4` (for now the note doesn't change a drum's sound).

The spaces are only there to line things up for people: the player only needs at least one space between the
parts.

### Effects

Effects are written as in `.xm` files: a character for which effect, then two hex digits (0-9 and A-F) for how
much. **Version 1 of the player plays no effects yet**, but the format has room for them, so songs written now
will keep working. The ones the plan has in mind, with their `.xm` codes:

| Code | Effect | Example |
|---|---|---|
| `0xy` | Arpeggio: the note, then x semitones up, then y up, very fast (a chiptune chord) | `047`: a major chord |
| `1xx` | Slide the pitch up | `110` |
| `2xx` | Slide the pitch down | `210` |
| `3xx` | Slide to the note in this cell | `308` |
| `Axy` | Volume slide: x up or y down each tick | `A04`: fade down |
| `Bxx` | Jump to position xx in the order list | `B00` |
| `Cxx` | Set the volume (like the volume part) | `C20` |
| `Dxx` | End this pattern here; start the next at row xx | `D00` |
| `ECx` | Cut the note after x ticks | `EC3` |
| `EDx` | Start the note x ticks late | `ED2` |
| `Fxx` | Set the speed (under 20 hex) or the bpm (20 hex and over) | `F06`, `F96` |

"Ticks" are the small steps inside a row: `speed 6` means 6 ticks a row.

## An example: the tune from test 6

Lead, bass, harmony stabs and drums: the 4 bars of Korobeiniki that test 6 played, as one pattern played twice.

```
TECHNOBIT SONG 1
title Korobeiniki
message A traditional Russian tune.
bpm 150
speed 6

instrument 01 lead  square volume=64
instrument 02 bass  square volume=64
instrument 03 stab  square volume=40
instrument 04 kick  kick   volume=56
instrument 05 snare snare  volume=56
instrument 06 hat   hat    volume=56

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

## Size

The micro:bit has about 20 KB for all its files, the player included. A 64-row pattern written out like this is
about 4.4 KB, so a song with 3 different patterns is about 13 KB. Reusing a pattern in the order list costs
almost nothing. The tracker page will show how much room a song takes.

## Decided (12 Dec 2026)

- **Symbols as in `.xm` files** (as OpenMPT shows them): `...` for "nothing new", `===` for "stop".
- **Row numbers** at the start of every row.
- **Volume 0-64**, as in `.xm` files.
- **Follow what `.xm` files do in most cases** (Kuro): each pattern has its own number of rows (1-256, usually
  64), every row written out like a tracker; timing by `bpm` and `speed`; a `restart` position; notes C-0 to
  B-7. One difference: instruments go up to 99 (not 128), so the instrument column stays two characters.
- **The full `.xm` cell:** note, instrument, volume, effect (Kuro: "we want effects and stuff"). The player
  plays effects later; the format has room for them now.
