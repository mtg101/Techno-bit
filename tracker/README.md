# The Techno:bit tracker

A web page for writing songs for [Techno:bit single](../single/): one micro:bit V2 playing a whole 4-track tune.
It works like the classic trackers (ProTracker, FastTracker): tracks side by side, rows running down the page,
notes typed on the computer keyboard as if it were a piano, patterns and an order list. Its instruments are
made from waves, not recordings, because that's what a micro:bit can play.

**To use it:** open **[https://mtg101.github.io/Techno-bit/tracker/](https://mtg101.github.io/Techno-bit/tracker/)** in a browser (Chrome, Edge or Firefox). Nothing to
install. Or open [index.html](index.html) from a copy of this project: it works straight from the disk. Your song
is kept in the browser between visits, but save it as a file too. **New** starts an empty song.

**Two ways to write a song** (the switch at the top left): the **Tracker**, the full thing, and the **Beat
maker**, a grid like MakeCode's melody editor. The first time you open the page it opens the Beat maker with
a little song made in it, First beats: press **▶ Song**. After that the page opens the way you last used.
In the Tracker a first visit opens Korobeiniki. A link can pick: `index.html?mode=beats` or `?mode=tracker`.

**A fresh start, for a club's shared laptops:** `index.html?fresh` forgets everything the browser kept (the song,
the mode, the octave and step, the OLED screen and LED strip settings) and opens as on a first visit: the Beat
maker with First beats (`?fresh&mode=tracker`: the Tracker with Korobeiniki). Use it for the club's link or QR
code: https://mtg101.github.io/Techno-bit/tracker/?fresh. Then `fresh` comes out of the address, so reloading
the page keeps your work; Undo brings back the song the laptop had before.

**The Beat maker:** a grid for each track (**Melody**, **Bass**, **Harmony**, **Drums**): 16 beats across, 8
notes up (8 drums on the Drums grid). Click a square to put that note on that beat, click it again to take it
off: one note a beat on each track, like MakeCode, but the 4 tracks play together, so a beat can have 4 notes
(the other tracks' notes show as dots; under each beat's number, a mark in each other track's colour shows it
plays on that beat, drums too). **Scale** picks the 8 notes: C pentatonic (the start: C D E G A, no two
notes a semitone apart, so whatever you click sounds fine together), A minor pentatonic, C major (MakeCode's own)
and A minor; changing it moves your notes to the same rows of the new scale. Each track has a ready-made sound,
added to the song's instruments the first time it's needed. **The song** (above the grid) shows the patterns in
order, the one on the grid lit: click one to go there. Under it, **Play again**, **Remove**, **◀ Move** and
**Move ▶** change the order (the Tracker's order list, the lit place), and **+ Add after this…** puts in 16 new
beats, a copy of these, or any pattern the song has (one you removed, too). **M** and **S** by each tab mute
a track or play it alone (solo), as in the Tracker: the same settings. The OLED screen and LED strip settings are under the grid. It's the same song: switch to the Tracker to see what you made, as notes in
rows (a beat is 4 rows; an empty beat after a note gets a `===`, so a note lasts a beat; the same note on the next
beat gets a `===` on the beat's last row, so the two don't run together into one long note). A track with things
the grid can't show (notes between the beats, effects, notes off the scale) is shown greyed out, to change in
the Tracker. A song like that (a Tracker song from the Examples, a file opened, an import, a link, or the song you
had when you switch) gets a box saying so, with a button to open it in the Tracker.

**▶ Show me** (top left) is a quick guide: it makes a little song in front of you, pressing the real keys and
buttons, with each key shown big and what it clicks lit up. In the Tracker: a drum beat, then a tune, typed. In
the Beat maker, its own guide: drums, a bass and a tune clicked into the grid, solo, a new scale, a second
pattern, the song. Pause, Next and Stop as you'd expect
(Space pauses, Esc stops). At the end you keep its song or go back to yours; your song is safe all the way through.

**Examples** (top of the page) opens a song to play and take apart, in two groups. **Beat maker songs**, made
of whole beats, for the Beat maker: First beats, four traditional tunes (Twinkle Twinkle Little Star, Mary Had a
Little Lamb, London Bridge, Au Clair de la Lune) and three new ones (Night Drive in A minor pentatonic, Robot
Dance in C major, Sad Robot in A minor). **Tracker songs**: eleven tracks in old-school styles (Korobeiniki, Canon, Neon Grid, Pixel
Quest, Starfield, and six winter songs: Jingle Bells, Deck the Halls, We Wish You a Merry Christmas, Carol of the
Bells, Maoz Tzur, The Skaters' Waltz). The page sorts them itself: a song is a Beat maker song if the grid can
show every pattern it plays. They're the songs in [single/songs/](../single/songs/). A link can open one: `index.html?example=0` opens the
first (1, 2... the others, in the menu's order).

## What's on the page

On a phone, or a tablet held upright, the page shows one part at a time: tabs along the bottom pick **Pattern**,
**Song** (the files, title, order list and Send), **Instruments** or **Extras** (the OLED screen and LED strip), and
the play buttons stay at the top. On a phone the pattern shows short cells (the note and the instrument), so the
4 tracks fit; the line below the pattern says everything in the cell at the cursor. Under the pattern, a **note
pad** stands in for the keyboard: tap a cell, then a key of its little piano to put that note in (and hear it),
with the octave and the instrument beside it, and ===, Clear, and up / down.

- **? Help** (top left): how trackers work, step by step (rows, tracks, cells, notes, patterns, instruments,
  effects), with buttons to hear notes, 4 tracks together, and each effect.
- **The pattern** (the middle): 4 tracks. Each cell is a note, an instrument, a volume and an effect, like
  `C-4 01 v48 A04`. Click a cell, then type: the bottom row of letters (Z S X D C V...) is a piano keyboard, the
  row above it the octave up; `1` is `===` (stop). The full list of keys and effects is under **Keys and effects**
  at the bottom of the page, and the line above it explains whatever the cursor is on. Above each track, **M**
  mutes it and **S** (solo) plays only it, even while the song plays.
- **Select, copy and transpose:** Shift+arrows (or drag with the mouse) selects a block of cells. Ctrl+C, Ctrl+X
  and Ctrl+V copy, cut and paste it; Delete clears it; Ctrl+↑/↓ moves its notes a semitone, Ctrl+Shift+↑/↓ an
  octave (with nothing selected: the note at the cursor).
- **The order list** (left): which pattern plays when. Repeat a pattern, make a new one, copy one.
- **The instruments** (right): pick one to change it: its wave (square, triangle, saw, noise, or one you draw)
  and its envelopes (volume, pitch and duty, one number a tick). The note buttons play it, and each one's ▶ in
  the list plays it on the note the song uses it for most (so a drum sounds like a drum, a bass like a bass).
- **Sets of instruments** (right, below): ready-made drum kits, melody and bass sounds, the band's sounds and
  game sounds. Try them, add one or the whole set.
- **Play**: the whole song, the pattern (round and round), or from the cursor. The sound is the micro:bit's:
  the page plays the song with a copy of the player, sample for sample the same (only the noise is different
  random numbers).
- **The meter** (top right): how big the compiled song is, how much of the micro:bit's file space the player and
  song take (and the OLED screen's program, if it's on), and whether the board has the memory to play it.
- **OLED screen** (left, below the order list): for a micro:bit with a little screen plugged in. Pick what it
  shows (the tracker view, level bars, notes, waves or scope) and the beat flash; the pretend screen shows what
  the board's will as the song plays. It's a setting of the page, kept
  in the browser, not part of the song. Wiring: [single/README.md](../single/README.md#an-oled-screen-optional).
- **LED strip** (left, below the OLED screen): for a micro:bit with a strip of lights on pin 1. Pick how it lights
  up (a level meter, a note rainbow or track lights) and how many lights it has; the pretend strip shows what the
  board's will (brighter: the real one is kept dim). One extra at a time: picking the strip turns the OLED screen
  off, and the other way round. Wiring: [single/README.md](../single/README.md#an-led-strip-optional).
- **Send to micro:bit** and **Download .hex** (top right): put the song on a micro:bit (below).
- **Share…** (top): take the song home with a phone (below).

## Putting a song on the micro:bit

You need a **micro:bit V2** (the one with a speaker) and a USB cable.

- **Send to micro:bit** (Chrome or Edge): plug the micro:bit in and press it. The first time, the browser shows a
  box: pick the micro:bit and press **Connect**. After that, each press sends the song straight on (it remembers
  the board until you close the page). Only what changed is sent, so a second send is quicker.
- **Download .hex** (any browser): saves the song as one `.hex` file. Copy it onto the **MICROBIT** drive (drag it
  there, as you would onto a USB stick): the micro:bit's light flashes while it copies.

Either way, the song starts playing at once. **A** pauses it, and **A** again carries on; **B** stops it, and while it's paused or stopped, **B** starts it again from the beginning (so does **A** after a stop).

The `.hex` holds MicroPython with the player (`main.py`) and the song (`song.bin`) inside (and `oled.py`, the
screen's program, if the OLED screen is on: only the effects picked, shortened too; or `strip.py`, the LED strip's,
the same way) (checked byte for
byte against the flash script we use on the PC). The player the page puts on the board is a **shortened** copy
(names made short, so songs get about 12 KB of room instead of 7): it plays exactly the same, but it isn't for
reading. To read or change the player, use the explained one,
[single/player/main.py](../single/player/main.py), or its copy without comments for the
[micro:bit Python editor](https://python.microbit.org/),
[single/player/editor/main.py](../single/player/editor/main.py): open it there, add your `song.bin` (**Save
song.bin**) to the project, and send it from there.

**Save song.py** saves the song as text (the [song format](../single/docs/song_format.md)): that's the copy to
keep, and **Open** reads it back.

## Taking a song home

**Share…** shows the song as a QR code. Point a phone's camera at it and tap the link: the phone opens a simple
page with the song (▶ Play) and a **Send this link to your computer** button (email, a message: whatever the
phone offers). On the computer, the link opens the song in the tracker, ready to play, change and put on a
micro:bit. The browser keeps it after that; **Save song.py** keeps a file of it.

**The whole song is inside the link**, after the `#`: nothing is uploaded or stored anywhere, so there are no
accounts, and only people with the link have the song. (The part after `#` isn't even sent to the website.) Keep
the link: it's the only copy until it's opened. [share.js](share.js) packs the song small enough for a QR code a
phone reads easily: written a track at a time, squeezed (deflate, as in .zip files), and written with the 43
characters QR codes store most compactly; a song of 9 patterns is a link of about 1,600 characters. A song too
big for one QR code says so: take its song.py home instead.

## Importing a .mod or .xm

**Import…** opens a song from another tracker: a ProTracker `.mod` (Amiga) or a FastTracker 2 `.xm` (PC). A box
says what Import does; choose a file there (or try one of CityXen's songs, from [mods/](mods/README.md)). Then it
says what's in the file and ticks its 4 busiest channels: tick the 4 you want as our tracks. Then it comes in as a new
song (Undo brings back the one you had):

- the notes, patterns, order list, bpm and speed (a row lasts as long as it did there);
- the volumes, as the original plays them (the volume column, each sample's own volume, a note that keeps the
  volume before it);
- the effects we have (arpeggio, volume slide, jump, volume, pattern break, cut, delay, speed; pitch slides are
  kept for when the board plays them). A report lists what was left out: other effects, other channels.

A tracker's samples are recordings, which the micro:bit can't play, so the next step gives each one of our
instruments instead (from the sets), with a guess for each:

- **which instrument:** from the sample's name (kick, BD, snare, hat, bass, piano, strings...), or else from the
  sound itself: a short sound that doesn't loop is a drum (a noisy one a hat or snare, a smooth low one a kick);
  one that loops is tuned (a bass if it's low, a lead if not);
- **its shift:** the page measures the sample's pitch, so if a sample sounds an octave lower than its notes say
  (common: it depends on how it was recorded), our instrument's notes move down an octave too;
- **drum:** a drum's notes all become C-4, where our drums sound right.

▶ plays the original sample and ours, to compare; change any of them. The imported instruments keep the samples'
names (one with no name, or one another sample shares, is called after ours: kick, kick2). Only import songs you're allowed to use, and don't share someone else's song as yours. Four to try, which
CityXen lets anyone use (with credit): [mods/](mods/README.md).

## How it's made

Plain HTML and JavaScript; the only libraries are the micro:bit Educational Foundation's, for the micro:bit (in [lib/](lib/)):

| File | What it does |
|---|---|
| [index.html](index.html), [style.css](style.css) | The page and its look |
| [song.js](song.js) | The song format: reads and checks a `song.py`, writes one, and compiles `song.bin`. A copy of [compile_song.py](../single/tools/compile_song.py), checked to make the same bytes |
| [player.js](player.js) | The player's sound: a copy of [main.py](../single/player/main.py)'s mixing, ticks and effects, checked against it sample for sample (and each track's level, for the pretend screen's bars) |
| [sets.js](sets.js) | The sets of instruments, written in the song format |
| [tracker.js](tracker.js) | The page: the grid, the keys, the panels, playing and saving |
| [beats.js](beats.js) | The **Beat maker**: reads a pattern's tracks as beats, writes clicks back as notes, the scales |
| [tour.js](tour.js) | **▶ Show me**, the quick guides: their steps (what each says, what it presses) are the lists `STEPS` (the Tracker) and `BEAT_STEPS` (the Beat maker) |
| [share.js](share.js) | **Share…**: the song packed into a link, and back. Checked by [check_tracker.py](../single/tools/check_tracker.py) (every song comes back the same) |
| [import.js](import.js) | Reads `.mod` and `.xm` files into our songs, for **Import…**. Checked by [check_import.py](../single/tools/check_import.py) |
| [board_player.js](board_player.js) | The player the page puts on the micro:bit (Send, Download .hex, Save player): shortened, line for line the same as the player. Made by [make_editor_copy.py](../single/tools/make_editor_copy.py): don't change it here |
| [board_oled.js](board_oled.js) | The OLED screen's program for the micro:bit: a shortened copy of [oled.py](../single/player/oled.py) for each choice of effects. Also made by make_editor_copy.py |
| [oled.js](oled.js) | The pretend OLED screen: a copy of oled.py's drawing, checked by [check_oled.py](../single/tools/check_oled.py) to draw the same dots |
| [board_strip.js](board_strip.js) | The LED strip's program for the micro:bit: a shortened copy of [strip.py](../single/player/strip.py) for each effect. Also made by make_editor_copy.py |
| [strip.js](strip.js) | The pretend LED strip: a copy of strip.py's colours, checked by [check_strip.py](../single/tools/check_strip.py) to light the same |
| [examples.js](examples.js) | The songs in [single/songs/](../single/songs/), for the **Examples** menu. Also made by make_editor_copy.py |
| [lib/microbit_lib.js](lib/microbit_lib.js) | The libraries python.microbit.org uses: [microbit-connection](https://github.com/microbit-foundation/microbit-connection) (pair with a micro:bit and send it a hex over WebUSB) and [microbit-fs](https://github.com/microbit-foundation/microbit-fs) (put files into MicroPython's hex), bundled into one script |
| [lib/micropython_hex.js](lib/micropython_hex.js) | [MicroPython v2.1.2 for the micro:bit V2](https://github.com/microbit-foundation/micropython-microbit-v2/releases), as a script. Loaded only when you first send or download |
| [lib/qrcode.js](lib/qrcode.js) | [qrcode-generator](https://github.com/kazuhikoarase/qrcode-generator) 1.4.4 by Kazuhiko Arase (MIT): draws the QR codes for **Share…** |
| [lib/LICENSES.txt](lib/LICENSES.txt) | Their licences (MIT, and BSD for nrf-intel-hex inside the bundle) |

The page is tested in a hidden Chrome with the sound off, and its copies of the Python are checked against it:
see [tests/](../tests/README.md).

### The libraries

`lib/microbit_lib.js` is made from [lib/microbit_lib_entry.js](lib/microbit_lib_entry.js) with Node.js, in an
empty folder:

```
npm install @microbit/microbit-connection@1.0.3 @microbit/microbit-fs@0.11.0 esbuild
npx esbuild microbit_lib_entry.js --bundle --format=iife --global-name=MicrobitLib --minify --target=es2020 --outfile=microbit_lib.js
```

then the header comment from the old `microbit_lib.js` goes back on top. `lib/micropython_hex.js` is
MicroPython's `.hex` file as one string: `const MICROPYTHON_HEX = "...";`. To change MicroPython's version, change
it here and in `C:\bin\microbit_flash.py` together, so the two keep making the same hex.
