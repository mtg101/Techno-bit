# Techno:bit single

One BBC micro:bit V2 plays a whole tune on its own: a MicroPython program mixes several voices (bass, lead,
drums...) and plays them through the built-in speaker.

This is different from [the band](../band/), where each micro:bit plays one track. MakeCode can't mix several
sounds into one, so this version is written in MicroPython (for example in the editor at
[python.microbit.org](https://python.microbit.org/)).

**Where things stand:** the micro:bit can do it. The player in [player/](player/) plays a song of 4 voices (lead,
bass, harmony and drums) cleanly, with most of the effects, and a whole song fits on the board. Each song
describes its own instruments, like a tracker file. How a song is written down:
[docs/song_format.md](docs/song_format.md). The first whole song is in [songs/](songs/). Songs are written in
[the tracker](../tracker/README.md), a web page that plays them as the micro:bit does. The plan is in
[PLAN.md](../PLAN.md).

## The player

[player/main.py](player/main.py) is the player, and [player/song.py](player/song.py) is a song for it: the tune
from test 6, written in the [song format](docs/song_format.md). The player reads the song, draws its sounds (about
a second), then plays it with a ♪ on the LEDs. Like a tracker, it goes round the song until you stop it. The buttons:
**A** pauses it, and **A** again carries on;
**B** stops it, and while it's paused or stopped, **B** starts it again from the beginning (so does **A** after a stop).

Every sound comes from the song's own **instruments**: a wave (square, triangle, saw, noise, or one you draw
with up to 32 numbers, as on the Game Boy) and envelopes that change its volume, pitch and duty a tick at a time.
The player has no sounds built in: even the kick, snare and hat are instruments in the song. It plays notes,
note-offs, the volume column, and most of the effects: arpeggio (`0`),
volume slide (`A`), jump (`B`), set volume (`C`), pattern break (`D`), note cut and note delay (`EC`, `ED`),
speed and bpm (`F`). Pitch slides come later. The [song format](docs/song_format.md#effects) lists which.

**Fitting the board:** the micro:bit has only about 20 KB for all its files, so neither file goes on as it is:

- **The song is compiled.** `song.py` is text, for people: 5 KB for one pattern. On the PC,
  [tools/compile_song.py](tools/compile_song.py) packs it into `song.bin` (587 bytes), and that's what the player
  reads. It also checks the song and says which line has a mistake. Change `song.py`, then compile it again:
  `python tools/compile_song.py` (from this folder).
- **The player loses its comments.** With all its explanations it's 27 KB. Without them, and indented with tabs
  instead of spaces (a tab is 1 byte, 4 spaces are 4), it's 13 KB. The tracker page uses a copy that's
  shortened as well (below): 8.4 KB, so its songs get about 12 KB instead of 7.

So there are two copies of the player:

- [player/main.py](player/main.py): the player with all its explanations. **Read this one.**
- [player/editor/](player/editor/): the same player without its comments, and the compiled song, **for putting
  on a micro:bit** with the [micro:bit Python editor](https://python.microbit.org/): open `main.py`, then add
  `song.bin` to the project (the editor can't show it, but it puts it on the board), then **Send to micro:bit**.
  Every line is where it is in the explained player, so if an error names a line, look it up there.

The copy is made by [tools/make_editor_copy.py](tools/make_editor_copy.py), which compiles the song for it too:
run it (from this folder) after changing the player or the song; `python tools/make_editor_copy.py --check` says
whether everything is up to date. It also makes the [tracker](../tracker/)'s copy (`board_player.js`), the one
its **Send to micro:bit**, **Download .hex** and **Save player** use: the same player again, but **shortened**
(our own names made one or two letters long, spaces it doesn't need taken out). That's unreadable, on purpose:
it's for creatives who only want their song on the board, and it leaves them about 12 KB for songs instead of 7.
Every line still stays where it was, so if the board reports an error on a line, look up the same line in the
explained player. `tools/check_tracker.py` plays every song with it too, sample for sample the same. (Our own flash script, `C:\bin\microbit_flash.py main.py song.bin`, takes the
comments out and indents with tabs by itself when files don't fit, so from VS Code the explained player can be
flashed as it is, with `player/song.bin`.)

## A louder speaker

The built-in speaker is tiny, and four voices share it. Each voice gets only a quarter of its swing, so a song
sounds quieter than one board playing a single note in [the band](../band/). Making the samples bigger doesn't
help: the speaker is already as loud as it gets. For real volume, clip on a speaker. The micro:bit sends the
same sound to **pin 0** as to its own speaker, so the player needs no changes.

Any speaker with a 3.5 mm **AUX IN** socket will do: a Bluetooth speaker, or computer speakers with their own power.
You need a 3.5 mm aux cable (a plug at both ends) and two croc clip leads.

![Pin 0 clipped to the plug's tip, GND clipped to its sleeve, the other plug in the speaker's AUX socket](docs/speaker_wiring.svg)

1. **Turn the speaker's volume right down**, and switch it to AUX. Many speakers switch by themselves when a
   cable goes in; some have a mode button.
2. Plug one end of the aux cable into the speaker.
3. On the other plug, clip **GND** to the **sleeve** (the long part nearest the handle), then **pin 0** to the
   **tip**. The ring in between isn't used. Clip GND first: without it you get a buzz or nothing.
4. Make sure the two clips don't touch each other.
5. Play a song (the player, or **Send to micro:bit** from the tracker), then turn the speaker up slowly.
   **B** stops it, as always.

If it doesn't work: no sound usually means the speaker isn't on AUX or the GND clip has slipped. A loud buzz means
GND isn't connected. The built-in speaker keeps playing too.

## Headphones

Wired headphones clip on the same way as a speaker's aux cable: **GND** to the plug's **sleeve**, **pin 0** to its
**tip**. They're good for a noisy room (our club's crocodile clips and headphones worked well).

![Pin 0 clipped to the headphones' plug's tip, GND to its sleeve; a 4-part headset plug has GND on its 2nd ring](docs/headphones_wiring.svg)

1. **Hold the headphones away from your ears** at first: there's no volume knob, and the micro:bit drives them
   straight from pin 0.
2. Clip **GND** to the **sleeve**, then **pin 0** to the **tip**, and keep the two clips apart.
3. Play a song. **B** stops it.

- **Only the left ear?** The tip is the left ear and the ring the right. Let the red clip's jaws grip the tip and
  the ring together, and both ears play.
- **Headphones with a microphone** (a phone headset) have a plug in **4 parts**: tip (left), ring (right), a
  second ring (ground), sleeve (microphone). On those, clip **GND to the second ring**, not the sleeve. Count the
  black bands: 3 bands means 4 parts.

## An OLED screen (optional)

A little screen can show the song as it plays. It's an extra: without it, the song plays just the same.

**The screen:** a 0.96" **SSD1306 OLED, 128x64, I2C** (4 pins: GND, VCC, SCL, SDA). The two-colour kind is
yellow for its top strip and blue below. Wire it to the micro:bit through an edge connector breakout (pins 19 and
20 aren't on the big rings):

| Screen | micro:bit |
|---|---|
| VCC | 3V |
| GND | 0V (GND) |
| SCL | pin 19 |
| SDA | pin 20 |

![The micro:bit in an edge connector breakout: 3V to the screen's VCC, GND to GND, pin 19 to SCL, pin 20 to SDA](docs/oled_wiring.svg)

Only pins 19 and 20 work: MicroPython on the micro:bit uses them for I2C and ignores others.

**What it shows:** the song's title, and where it is (its place in the order list and the pattern) in the yellow
strip, and one of these effects below (one at a time):

- **Tracker view:** 6 rows of the pattern, the playing row lit up, scrolling as it plays.
- **Level bars:** a bar for each track, jumping with how loud it is, with a peak dot that falls slowly.
- **Notes:** each track's note as a dot, high notes high, drawn across the screen like a heart monitor: the tune
  draws its own shape (runs, chords, the bass line).
- **Waves:** each track's wave as it is right now, in 4 windows: square, triangle, saw and noise look different,
  and you can see the volume and the duty change. Each window shows 4 ms, so a high note fits more waves in.
- **Scope:** the sound going to the speaker, all 4 tracks mixed, as an oscilloscope shows it.
- **Beat flash** (on or off): the screen lights up bright on each note of one track (the drums, usually), and
  fades back.

**Putting it on:** in the [tracker](../tracker/), pick the effect under **OLED screen** (left). **Send to
micro:bit** and **Download .hex** then put the screen's program, `oled.py`, on the board with the song; **Save
player** saves it beside `main.py`. Only the effect picked goes on, because files are tight: it takes 4.3-6 KB
of the 20 KB, so a song gets about 6-7 KB instead of 12. The meter counts it, and the memory too (5-12 KB: the
tracker view needs the most, as it keeps every note's letters ready). The page's pretend screen shows what the board's will.

**How it works:** [player/oled.py](player/oled.py) is the screen's program, fully explained. The sound comes
first: `main.py` plays the song with `audio.play(..., wait=False)`, so MicroPython stops whatever else is
running to make each sound frame. In the time left, `main.py`'s loop calls the screen's `step()`, which does one
small thing each time: draws a picture, or sends 32 bytes of one (a whole picture is 1 KB, about 25 ms to send:
too long to send in one go). Only the parts that changed are sent. A board test found this leaves the sound
alone, and in listening tests Kuro heard no difference. `oled.py` is too big for the board with its
explanations, so `tools/make_editor_copy.py` makes shortened copies, one for each effect (with and without
the flash), for the
tracker (`tracker/board_oled.js`); `tools/check_oled.py` checks the tracker's pretend screen draws exactly the
same dots. The letters are the classic "glcdfont", from Tinkertanker's
[OLED extension for MakeCode](https://github.com/tinkertanker/pxt-oled-ssd1306) (MIT licence).

## An LED strip (optional)

A strip of coloured lights can light up with the song. Unlike the screen, it needs no breakout: three crocodile
clips. It's an extra too, and **one extra at a time**: the screen or the strip, not both (both at once can be too
much for the board).

**The strip:** a **WS2812B** strip (sometimes called NeoPixels), up to 30 lights. Clip onto the strip's input
end: the end the little arrows on the strip point away from. Go by the labels on the strip: the wires' colours
differ from strip to strip (ours are below).

| Strip | micro:bit |
|---|---|
| + or 5V (red) | 3V |
| GND (white) | GND |
| DIN, data in (green) | pin 1 |

![3V clipped to the strip's +, GND to its GND, pin 1 to its DIN, at the strip's input end](docs/strip_wiring.svg)

Pin 0 is the speaker's, so the strip uses pin 1. The micro:bit's 3V can't drive the lights bright: the voltage
drops and blue goes first. So the player keeps them dim (32 of 255), where a WS2812B strip shows every colour.
**Clip on firmly**, right round the micro:bit's rings: a clip that only just touches is the commonest problem.
If a strip lights only red, or only some of its lights, check the crocodile clips first: a clip that grips badly on 3V or GND loses some of
the voltage, and red needs the least (about 2V; green and blue about 3V), so it's the colour left. Our M5Stack
SK6812 strip (made for 5V) lit only red one day and every colour the next, re-clipped.

**Wires to clip onto:** if the strip ends in a plug, a 3-pin JST-to-wire lead saves poking pins into it. Its
wires come covered and need stripping (taking the end of the plastic off): a wire stripper for **thin** wire does
it (one that goes down to 24 AWG). Our JST leads' wires are 22 AWG: copper about 0.64 mm across (0.33 mm²).

**A fun fact: AWG runs backwards.** AWG (American Wire Gauge) sizes wire by how many times it was pulled through a
die (a plate with a hole) to make it thinner: more pulls, thinner wire, so a **bigger number is a thinner wire**.
Every 6 gauges halves the width (22 AWG is 0.64 mm across, 28 AWG 0.32 mm); every 3 gauges halves the copper's
area. A stripper marked "0.75" with no unit means 0.75 mm² of copper (about 1 mm across, lamp flex): far too big
for these wires.

**What it shows** (one at a time):

- **Level meter:** how loud the song is, as a bar of lights: green, then yellow, then red, with a peak light that
  falls slowly.
- **Note rainbow:** each new note lights the first light in its note's colour (C red, round the rainbow to B
  pink), and the colours run along the strip. It follows the first track playing a note on each row.
- **Track lights:** the strip in 4 parts, one for each track (light *i* for track *i* × 4 ÷ the number of lights,
  rounded down: 8 lights make 2 each, 30 make 8, 7, 8 and 7), lit in the colour of the instrument it's playing
  (instrument 1 red, 2 blue, 3 green, 4 yellow, 5 purple, 6 cyan, 7 orange, 8 pink; then round again), brighter
  as it's louder.

**Putting it on:** in the [tracker](../tracker/), pick the effect under **LED strip** (left) and how many lights
your strip has (it starts at 30, the most; there's no way for the board to find out: a strip only listens; on a longer strip the rest stay dark: the player darkens the first 60 as it starts). **Send to micro:bit** and **Download .hex** then put the strip's program, `strip.py`, on the
board with the song; **Save player** saves it beside `main.py`. Only the effect picked goes on (about 1.1-1.2 KB).
The page's pretend strip shows what the board's will.

**How it works:** [player/strip.py](player/strip.py) is the strip's program, fully explained. Like the screen,
`main.py`'s loop calls its `step()` in the time the sound leaves: the meter and the track lights look at the song
every 30 ms, the rainbow on each new row, and the lights are sent only when they change (10 lights take about
1 ms to send; on 30 lights a board test found each effect kept the song's time). A board test found the song kept its time with the strip and the screen together (one play of
Canon), but a longer one (Korobeiniki, two or three times round) began to stutter: so it's one at a time, until we
find out why. `tools/make_editor_copy.py` makes a shortened copy for
each effect (`tracker/board_strip.js`), and `tools/check_strip.py` checks the tracker's pretend strip lights
exactly the same colours.

## Songs

Five whole songs, each a 64-row track as on the Amiga: 4 channels, 64 rows a pattern, a row a sixteenth note.

- [korobeiniki.py](songs/korobeiniki.py): Korobeiniki (traditional, the Tetris tune), arranged for Techno:bit:
  lead, arpeggio chords, octave bass, drums on one channel; the tune again an octave up with an octave flutter
  (`0C0`).
- [canon.py](songs/canon.py): Pachelbel's Canon in D as a real canon: each new variation comes in on track 1
  while the last one moves to track 2, over the ground bass.
- [neon_grid.py](songs/neon_grid.py): Amiga demoscene style: chords played as arpeggios, octave bass, drums on one
  channel, a saw lead.
- [pixel_quest.py](songs/pixel_quest.py): 8-bit game music: a thin pulse lead, chord stabs cut short, a bouncing
  bass.
- [starfield.py](songs/starfield.py): slow synthwave: saw strings, a saw bass with accents, a breakdown.
Eight songs made in the tracker's Beat maker (16 beats a pattern, one note a beat on each track), for the Beat
maker's examples. Four are traditional tunes (the tunes only, arranged for Techno:bit):

- [twinkle_twinkle.py](songs/twinkle_twinkle.py): Twinkle Twinkle Little Star (the French tune *Ah! vous
  dirai-je, maman*, 1761): C major, the verse again with a harmony.
- [mary_had_a_little_lamb.py](songs/mary_had_a_little_lamb.py): Mary Had a Little Lamb (US, 1830s): C pentatonic.
- [london_bridge.py](songs/london_bridge.py): London Bridge Is Falling Down (traditional English): C major.
- [au_clair_de_la_lune.py](songs/au_clair_de_la_lune.py): Au Clair de la Lune (traditional French, its first
  part): C pentatonic.

And four new ones:

- [first_beats.py](songs/first_beats.py): First beats: C pentatonic. What the tracker opens on a first visit.
- [robot_dance.py](songs/robot_dance.py): Robot Dance: C major techno, C, F and G chords, claps and a drum fill.
- [night_drive.py](songs/night_drive.py): Night Drive: A minor pentatonic, slow synthwave.
- [sad_robot.py](songs/sad_robot.py): Sad Robot: A minor, slow, Am, F, C and G chords, a harmony the second time.

Six winter songs, for a winter week (out of copyright, the tunes only, arranged for Techno:bit):

- [jingle_bells.py](songs/jingle_bells.py): Jingle Bells (J. L. Pierpont, 1857): sleigh bells on the drum track,
  arpeggio chords, a bell for the chorus.
- [deck_the_halls.py](songs/deck_the_halls.py): Deck the Halls (traditional Welsh): a saw lead; the second time
  round, a harmony a third below the tune.
- [we_wish_you.py](songs/we_wish_you.py): We Wish You a Merry Christmas (traditional English): a waltz, 3 beats a
  bar, so its patterns are 48 rows; an oom-pah-pah bass.
- [carol_of_the_bells.py](songs/carol_of_the_bells.py): Carol of the Bells (Mykola Leontovych's *Shchedryk*,
  1914): the four-note bell figure goes round while the parts build up over a falling bass; 48-row patterns.
- [maoz_tzur.py](songs/maoz_tzur.py): Ma'oz Tzur, the Hanukkah song (an old German folk tune; the traditional
  version, from the score in Wikipedia's article): a bell over arpeggio chords, then with a harmony.
- [skaters_waltz.py](songs/skaters_waltz.py): The Skaters' Waltz (Emile Waldteufel, 1882; its famous first tune,
  from the score in Wikipedia's article): a waltz in 48-row patterns, skates swishing on the drum track.

Korobeiniki's and Canon's notes come from the band's tunes; Neon Grid, Pixel Quest, Starfield and four of the Beat maker songs are new tunes,
written for Techno:bit.
Each song has its compiled `.bin` beside it, and each fits on the board. All of them are in the tracker's
**Examples** menu ([the tracker](../tracker/README.md)).

[tools/band_to_song.py](tools/band_to_song.py) turns any of the band's tunes into a song as it is (tracks 1-4, the
band's 32-row patterns and sounds): `python tools/band_to_song.py manic_miner`. (Manic Miner gets an eleventh
instrument, the band's tape-loading noise.)

To play a song on the micro:bit, compile it into a file called `song.bin` and put that on with the player:

```
python tools/compile_song.py songs/korobeiniki.py song.bin
```

## How it works, in short

- The speaker plays 7,812 samples (numbers from 0 to 255) a second, handed to it 32 at a time in an
  `AudioFrame`. 128 is silence.
- **A note** is a short loop of samples that holds a whole number of the note's cycles (A4: 71 samples hold 4
  cycles). The player reads 32 samples at a time from it and goes round and round, so a note can be held as long as
  you like.
- **Instruments:** before the song starts, the player draws every loop an instrument can need: each note it
  plays, at every step of its pitch envelope and every duty of its duty envelope. While playing, each tick (a
  sixth of a row at `speed 6`), a voice just switches to the right loop and sets its volume from the volume
  envelope. A drum is an instrument whose volume ends at 0: a kick is a square wave whose pitch drops a few
  semitones a tick; a snare is noise that fades.
- **Mixing:** each frame, the voices' 32 samples are added together.
- **Memory:** the patterns stay packed, as they are in `song.bin` (about 6 bytes a row); each row is unpacked just
  before it plays. Unpacked, every row would take 20 bytes, and memory is the micro:bit's tightest limit.
- **The song clock:** every note starts where it would be if it had been playing since the song began. Otherwise two
  voices playing the same note can start half a cycle apart and cancel each other out.

## The tests

These are the board experiments from phase 1 (the checks that run on a PC are in [tests/](../tests/README.md)).
Each test taught us something, so they're kept in order:

| Test | What it tries | What we found |
|---|---|---|
| [test_1_board.py](test_1_board.py) | No sound yet: which MicroPython is on the board, how much memory is free, what an `AudioFrame` can do, how fast mixing is | Adding frames is about 20 times faster than plain Python: fast enough for 4 voices |
| [test_2_two_voices.py](test_2_two_voices.py) | A lead and a bass playing Korobeiniki together | Steady, no gaps, but long notes click every step, like a drum |
| [test_3_held_notes.py](test_3_held_notes.py) | Held notes that jump back to a "loop point" | Works for some notes, not others (B4 is 18% out) |
| [test_4_phase_table.py](test_4_phase_table.py) | Each note drawn starting at many points in its cycle | A rough wobble you can hear |
| [test_5_exact_loops.py](test_5_exact_loops.py) | Exact loops and the song clock | Clean |
| [test_6_four_voices.py](test_6_four_voices.py) | 4 voices: lead, bass, harmony and drums | Clean, with 49 KB of memory to spare |

To run one: open [python.microbit.org](https://python.microbit.org/), load the file (**Open...**), plug in a
micro:bit V2 and **Send to micro:bit**, then **Show serial** to read what it prints. Tests 2-6 play through the
speaker; the LEDs show which part is playing.
