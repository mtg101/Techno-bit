// Techno:bit tracker: the pretend LED strip.
//
// A JavaScript copy of single/player/strip.py's colours: the same effects, the same sums, so the pretend strip
// under the pretend screen lights exactly as a strip on the micro:bit would. (tools/check_strip.py, in single/,
// checks the two make the same colours.)
//
//   const strip = Strip.make(effect, leds)    effect: meter, rainbow or tracks; leds: how many (1-30)
//   strip.meter(notes, levels)               each voice's note code and how loud (0-1), every 30 ms
//   strip.rainbow(codes)                     a new row: its 4 note codes (0: none)
//   strip.tracks(notes, insts, levels)       each voice's note code, instrument and how loud, every 30 ms
//   strip.colours                            each LED's colour: [red, green, blue], 0-255 (dim: at most BRIGHT)

"use strict";

const Strip = (function () {
    const BRIGHT = 32, EVERY = 30, FALL_EVERY = 4, STOP = 97;
    const DARK = [0, 0, 0];

    function colour(r, g, b) {
        return [Math.floor(r * BRIGHT / 255), Math.floor(g * BRIGHT / 255), Math.floor(b * BRIGHT / 255)];
    }

    const GREEN = colour(0, 255, 0), YELLOW = colour(255, 180, 0), RED = colour(255, 0, 0);
    const NOTE_COLOURS = [colour(255, 0, 0), colour(255, 64, 0), colour(255, 160, 0), colour(200, 220, 0),
                          colour(64, 255, 0), colour(0, 255, 64), colour(0, 255, 200), colour(0, 160, 255),
                          colour(0, 40, 255), colour(100, 0, 255), colour(200, 0, 255), colour(255, 0, 140)];
    const INSTRUMENT_COLOURS = [[255, 0, 0], [0, 60, 255], [0, 255, 0], [255, 200, 0], [160, 0, 255], [0, 255, 255],
                                [255, 90, 0], [255, 40, 160]];
    const SHADES = [INSTRUMENT_COLOURS.map(() => DARK)];
    for (let k = 1; k <= 4; k++) {
        SHADES.push(INSTRUMENT_COLOURS.map(([r, g, b]) => colour(Math.floor(r * k / 4), Math.floor(g * k / 4),
                                                                 Math.floor(b * k / 4))));
    }

    function make(effect, leds) {
        const meterColours = [];
        for (let i = 0; i < leds; i++) {
            meterColours.push(i < Math.floor(leds * 6 / 10) ? GREEN : i < Math.floor(leds * 8 / 10) ? YELLOW : RED);
        }
        const strip = {effect, leds, colours: new Array(leds).fill(DARK), height: 0, peak: 0, falls: 0, EVERY};

        strip.meter = function (notes, levels) {
            let total = 0;
            for (let v = 0; v < 4; v++) if (notes[v]) total = total + levels[v];
            const h = Math.min(leds, Math.trunc(total * leds / 2.5));
            strip.height = Math.max(h, strip.height - 1);
            strip.falls++;
            if (strip.height >= strip.peak) {
                strip.peak = strip.height;
                strip.falls = 0;
            } else if (strip.falls >= FALL_EVERY) {
                strip.peak--;
                strip.falls = 0;
            }
            for (let i = 0; i < leds; i++) {
                const lit = i < strip.height || (i === strip.peak - 1 && strip.peak > 0);
                strip.colours[i] = lit ? meterColours[i] : DARK;
            }
        };

        strip.rainbow = function (codes) {
            for (let v = 0; v < 4; v++) {
                const code = codes[v];
                if (code && code !== STOP) {
                    strip.colours.unshift(NOTE_COLOURS[(code - 1) % 12]);
                    strip.colours.length = leds;
                    return;
                }
            }
        };

        strip.tracks = function (notes, insts, levels) {
            const lit = [];
            for (let v = 0; v < 4; v++) {
                let k = 0;
                if (notes[v] && insts[v]) {
                    k = Math.min(4, Math.trunc(levels[v] * 4));
                    if (k === 0 && levels[v] > 0) k = 1;
                }
                lit.push(SHADES[k][(((insts[v] - 1) % 8) + 8) % 8]);
            }
            for (let i = 0; i < leds; i++) strip.colours[i] = lit[Math.floor(i * 4 / leds)];   // the strip in 4 parts
        };

        return strip;
    }

    return {make};
})();

if (typeof module !== "undefined") module.exports = Strip;
