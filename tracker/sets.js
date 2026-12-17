// Techno:bit tracker: sets of ready-made instruments, to add to a song.
//
// Each set is written as instruments in the song format (single/docs/song_format.md, Instruments), so the
// page reads them with the same checks as a song. Envelopes are one number a tick: a tick is about 17 ms at
// bpm 150. "Piano", "trumpet" and the rest are what they're meant to remind you of: a micro:bit speaker can
// only hint at them. Drums are played on C-4; play them higher or lower to change their pitch.

"use strict";

const SETS = [
    {
        name: "Drum kit: basic",
        tryAt: 49,  // the note the Try buttons play
        about: "Chiptune drums. Play them on C-4; a tom or kick played lower sounds lower.",
        text: `
instrument 01 kick
  wave square 50
  volume 64 56 48 40 32 24 16 8 0
  pitch -6 -9 -13 -16 -20 -23 -27 -30
instrument 02 boomkick
  wave triangle
  volume 64 60 54 48 40 32 24 16 8 0
  pitch 12 7 3 0 -3 -6 -9 -12 -15
instrument 03 snare
  wave noise
  volume 56 39 25 14 6 2 0
instrument 04 fatsnare
  wave noise
  volume 60 52 44 36 28 22 16 11 7 4 2 0
instrument 05 hat
  wave noise
  volume 40 14 2 0
instrument 06 openhat
  wave noise
  volume 36 32 28 25 22 19 16 13 10 8 6 4 2 0
instrument 07 clap
  wave noise
  volume 52 16 44 14 36 10 24 6 12 0
instrument 08 crash
  wave noise
  volume 48 46 44 42 40 38 36 34 32 30 28 26 24 22 20 18 16 14 12 10 8 6 4 2 0
instrument 09 tom
  wave triangle
  volume 60 54 48 42 36 30 24 18 12 6 0
  pitch 7 5 3 2 1 0 -1 -2
instrument 10 rim
  wave square 25
  volume 48 20 0
  pitch 24
instrument 11 cowbell
  wave square 50
  volume 48 40 34 28 22 16 10 4 0
  pitch 19
instrument 12 shaker
  wave noise
  volume 16 24 20 12 6 2 0
`,
    },
    {
        name: "Drum kit: the band",
        tryAt: 49,  // the note the Try buttons play
        about: "The band version's sounds, as Korobeiniki uses them. Drums on C-4; tom high on G-4, pew high on C-5, Hoover on E-4 or A-4.",
        text: `
instrument 01 tone
  wave square 50
instrument 02 kick
  wave triangle
  volume 64 53 43 32 21 11 0
  pitch 12 8 4 1 -3 -7
instrument 03 snare
  wave noise
  volume 52 46 40 33 27 21 14 8 2 0
instrument 04 clap
  wave noise
  volume 48 20 40 16 28 8 0
instrument 05 hat
  wave noise
  volume 28 16 4 0
instrument 06 openhat
  wave noise
  volume 30 28 26 24 22 20 18 16 14 12 10 8 6 4 2 0
instrument 07 crash
  wave noise
  volume ${Array.from({length: 49}, (_, t) => 42 - Math.floor(42 * t / 48)).join(" ")}
instrument 08 tom
  wave triangle
  volume 60 53 47 40 33 27 20 13 7 0
  pitch 8 7 6 5 4 3 2 1 0 -1
instrument 09 pew
  wave square 50
  volume 50 43 36 29 21 14 7 0
  pitch 30 26 22 18 13 9 5
instrument 10 hoover
  wave saw
  volume 57 54 52 49 46 44 41 38 35 33 30 27 0
  pitch 9 8 7 6 5 4 3 2 1 0
`,
    },
    {
        name: "Melody",
        tryAt: 61,  // the note the Try buttons play
        about: "Tunes and chords. They're only a bit like the real thing: the micro:bit can't do much more.",
        text: `
instrument 01 lead
  wave square 50
instrument 02 thinlead
  wave square 25
instrument 03 buzz
  wave square 12
instrument 04 piano
  wave square 50
  volume 64 56 50 46 42 39 36 34 32 30 28 27 26 25 24 23 22 21 20 19 18 17 16 15 14 13 12 11 10 9 8 7 6 5 4 3 2 1 0
  duty 50 40 30 25
instrument 05 trumpet
  wave saw
  volume 24 40 52 60 64 62 60 58 56
  pitch -1 -1 0
instrument 06 guitar
  wave square 25
  volume 64 52 44 38 34 30 27 24 22 20 18 16 14 12 10 8 6 4 2 0
  duty 12 18 25
instrument 07 organ
  wave 8 11 14 15 15 14 12 11 11 11 11 10 10 9 8 8 8 7 7 6 5 5 4 4 4 4 3 1 0 0 1 4
  volume 56
instrument 08 flute
  wave triangle
  volume 20 36 48 56 60
instrument 09 bell
  wave 8 14 15 13 11 11 12 11 10 11 12 11 11 13 15 14 8 1 0 2 4 4 3 4 5 4 3 4 4 2 0 1
  volume 64 58 52 47 42 38 34 30 27 24 21 18 16 14 12 10 8 6 4 2 0
instrument 10 strings
  wave saw
  volume 8 16 24 32 38 44 48 52 54 56
instrument 11 reed
  wave 8 13 15 14 11 10 10 10 10 9 8 8 9 8 8 7 8 8 7 7 6 7 7 6 5 5 5 5 4 1 0 2
instrument 12 majorchord
  wave square 50
  pitch | 0 0 4 4 7 7
instrument 13 minorchord
  wave square 50
  pitch | 0 0 3 3 7 7
`,
    },
    {
        name: "Bass",
        tryAt: 37,  // the note the Try buttons play
        about: "Low parts. Octave 3 and below: the speaker can't really play them, but their overtones carry the tune.",
        text: `
instrument 01 bass
  wave square 50
instrument 02 softbass
  wave triangle
instrument 03 sinebass
  wave 8 9 10 12 13 14 14 15 15 15 14 14 13 12 10 9 8 6 5 3 2 1 1 0 0 0 1 1 2 3 5 6
instrument 04 sawbass
  wave saw
  volume 64 56 50 46 44 42 40
instrument 05 pluckbass
  wave square 25
  volume 64 48 38 30 24 20 16 12 8 4 0
instrument 06 wobble
  wave square 50
  duty | 50 40 30 20 12 20 30 40
`,
    },
    {
        name: "Game sounds",
        tryAt: 61,  // the note the Try buttons play
        about: "Sound effects for game music.",
        text: `
instrument 01 laser
  wave square 50
  volume 56 48 40 32 24 16 8 0
  pitch 24 20 16 12 8 4 0 -4
instrument 02 powerup
  wave square 25
  volume 50 50 50 50 50 50 50 50 50 50 50 50 50 50 0
  pitch 0 0 4 4 7 7 12 12 16 16 19 19 24
instrument 03 coin
  wave square 50
  volume 48 48 48 48 40 32 24 16 8 0
  pitch 0 0 0 5
instrument 04 siren
  wave saw
  pitch | 0 1 2 3 4 5 6 7 6 5 4 3 2 1
instrument 05 explosion
  wave noise
  volume 64 60 56 52 48 44 40 36 32 28 24 20 16 12 8 4 0
instrument 06 blip
  wave square 50
  volume 48 0
instrument 07 pew
  wave square 50
  volume 50 43 36 29 21 14 7 0
  pitch 30 26 22 18 13 9 5
`,
    },
];

// Read each set's instruments with the song format's own checks: [{name, wave, volume, pitch, duty}, ...].
function setInstruments(set) {
    const text = 'SONG = """\nTECHNOBIT SONG 2\n' + set.text + "\norder 00\npattern 00 rows=1\n" +
        "00  ... .. ... ...  ... .. ... ...  ... .. ... ...  ... .. ... ...\n\"\"\"\n";
    const song = Song.readText(text, set.name);
    return Object.keys(song.instruments).map(Number).sort((a, b) => a - b).map(n => song.instruments[n]);
}

if (typeof module !== "undefined") module.exports = {SETS, setInstruments};
