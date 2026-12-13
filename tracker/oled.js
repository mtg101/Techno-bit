// Techno:bit tracker: the pretend OLED screen.
//
// A JavaScript copy of single/player/oled.py's drawing: the same letters, the same pages, the same bytes, so the
// pretend screen beside the grid shows what a screen on the micro:bit would. (tools/check_oled.py, in single/,
// checks the two draw exactly the same dots.) Only the drawing is copied: on the board the pictures go to the
// screen a piece at a time between sound frames; here they're drawn straight onto a canvas.
//
//   const screen = Oled.make(song, effect, flashTrack)  effect: tracker, bars, notes, waves or scope; flashTrack 0-4
//   screen.place(position, pattern)    the yellow strip's second line
//   screen.tracker(pattern, row)       the tracker view, with this row playing
//   screen.bars(heights)               the bars, from each voice's height now (0-48, as the player records them)
//   screen.notes(codes)                the notes' next column, from each voice's note code now
//   screen.waves(samples, levels)      each voice's wave: its sound's samples, and how loud (0-1)
//   screen.scope(before, latest)       the scope, from the last two frames for the speaker (32 samples each)
//   screen.beat(code) / screen.fade()  the beat flash: a row's note on the flash track; fading, every 15 ms
//   screen.pages                       8 pages of 128 bytes: one byte is 8 dots, the top dot its lowest bit
//   screen.bright                      the brightness (0-255)

"use strict";

const Oled = (function () {
    const WIDTH = 128, PAGES = 8;
    const FALL = 3, BARS_EVERY = 30, NOTES_EVERY = 30, PICTURE_EVERY = 40;
    const DIM = 0x20, FADE = 24, FLASH_EVERY = 15, USUAL = 0xCF;
    const STOP = 97;
    const NOTE_NAMES = "C-C#D-D#E-F-F#G-G#A-A#B-";
    // The letters from " " to "_", 5 columns each: the same "glcdfont" as oled.py (Tinkertanker, MIT licence).
    const FONT =
        "000000000000005f00000007000700147f147f14242a7f2a12231308646236495620500008070300" +
        "001c2241000041221c002a1c7f1c2a08083e08080080703000080808080800006060002010080402" +
        "3e5149453e00427f400072494949462141494d331814127f1027454545393c4a4949314121110907" +
        "3649494936464949291e000014000000403400000008142241141414141400412214080201590906" +
        "3e415d594e7c1211127c7f494949363e414141227f4141413e7f494949417f090909013e41415173" +
        "7f0808087f00417f41002040413f017f081422417f404040407f021c027f7f0408107f3e4141413e" +
        "7f090909063e4151215e7f09192946264949493203017f01033f4040403f1f2040201f3f4038403f" +
        "631408146303047804036159494d43007f4141410204081020004141417f04020102044040404040";

    // Each letter's 6 columns (the 5, then a gap), and a lit-up copy (dark on a lit bar), as in oled.py.
    const LETTERS = new Uint8Array(64 * 6), LIT_LETTERS = new Uint8Array(64 * 6);
    for (let i = 0; i < 64; i++) {
        for (let k = 0; k < 5; k++) LETTERS[i * 6 + k] = parseInt(FONT.substr((i * 5 + k) * 2, 2), 16);
    }
    for (let i = 0; i < 64 * 6; i++) LIT_LETTERS[i] = LETTERS[i] ^ 0xFF;

    // A page of text: words from column x, 6 columns a letter (small letters as capitals, "?" for anything else).
    function line(words, x, lit) {
        const letters = lit ? LIT_LETTERS : LETTERS;
        const page = new Uint8Array(WIDTH).fill(lit ? 0xFF : 0);
        let col = x;
        for (const ch of words) {
            let c = ch.codePointAt(0);
            if (c >= 97 && c <= 122) c -= 32;
            c -= 32;
            if (c < 0 || c > 63) c = 31;
            for (let k = 0; k < 6 && col < WIDTH; k++, col++) page[col] = letters[c * 6 + k];
        }
        return page;
    }

    function two(n) {
        return String(n).padStart(2, "0");
    }

    // A cell's 24 columns: a gap and its note (" C-4", " ...", " ==="), as oled.py's word().
    function word(code, lit) {
        let text;
        if (code === 0) text = " ...";
        else if (code === STOP) text = " ===";
        else {
            const n = (code - 1) % 12 * 2;
            text = " " + NOTE_NAMES.substr(n, 2) + Math.floor((code - 1) / 12);
        }
        return line(text, 0, lit).subarray(0, 24);
    }

    // Row r of a pattern as a page: 10 columns of padding, its number, its 4 notes, padding (oled.py's row_page).
    function rowPage(pattern, r, lit) {
        const page = new Uint8Array(WIDTH).fill(lit ? 0xFF : 0);
        page.set(line(two(r % 100), 0, lit).subarray(0, 12), 10);
        for (let v = 0; v < 4; v++) {
            const cell = pattern[r][v];
            page.set(word(cell ? cell[0] : 0, lit), 22 + v * 24);
        }
        return page;
    }

    // The song's lowest and highest note codes (the notes effect fits them to the screen's height).
    function noteRange(song) {
        let low = 255, high = 0;
        for (const rows of Object.values(song.patterns)) {
            for (const row of rows) {
                for (const cell of row) {
                    if (cell && cell[0] && cell[0] !== STOP) {
                        low = Math.min(low, cell[0]);
                        high = Math.max(high, cell[0]);
                    }
                }
            }
        }
        return low <= high ? [low, high] : [49, 49];
    }

    function make(song, effect, flashTrack) {
        const blank = new Uint8Array(WIDTH);
        const screen = {
            pages: Array.from({length: PAGES}, () => new Uint8Array(WIDTH)),
            effect, flashTrack,
            bright: flashTrack ? DIM : USUAL,
            height: [0, 0, 0, 0], peak: [0, 0, 0, 0], x: 0,
            BARS_EVERY, NOTES_EVERY, PICTURE_EVERY, FLASH_EVERY,
        };
        const [low, high] = noteRange(song);
        const title = Array.from(song.title).slice(0, 21).join("");
        screen.pages[0] = line(title, Math.floor((WIDTH - Array.from(title).length * 6) / 2), false);

        screen.place = function (position, number) {
            screen.pages[1] = line("pos " + two(position) + "/" + two(song.order.length) + "  pat " + two(number), 4, false);
        };

        screen.tracker = function (number, row) {
            const pattern = song.patterns[number];
            for (let line = 0; line < 6; line++) {
                const r = row - 2 + line;
                screen.pages[2 + line] = r < 0 || r >= pattern.length ? blank : rowPage(pattern, r, line === 2);
            }
        };

        screen.bars = function (heights) {
            const height = screen.height, peak = screen.peak;
            for (let v = 0; v < 4; v++) {
                const h = Math.max(heights[v], height[v] - FALL);
                height[v] = h;
                peak[v] = Math.max(h, peak[v] - 1);
            }
            for (let p = 0; p < 6; p++) {
                const page = new Uint8Array(WIDTH), top = p * 8;
                for (let v = 0; v < 4; v++) {
                    const fill = Math.max(0, Math.min(8, top + 8 - (48 - height[v])));
                    let byte = (0xFF << (8 - fill)) & 0xFF;
                    const dot = 48 - peak[v] - top;
                    if (peak[v] > height[v] && dot >= 0 && dot < 8) byte |= 1 << dot;
                    page.fill(byte, 2 + v * 32, 2 + v * 32 + 28);   // each bar 28 columns, 4 apart
                }
                screen.pages[2 + p] = page;
            }
        };

        screen.notes = function (codes) {
            // A new column at x (a dot for each voice's note), then 3 blank ones: only these change.
            const spread = Math.max(1, high - low);
            const column = [0, 0, 0, 0, 0, 0];
            for (let v = 0; v < 4; v++) {
                if (!codes[v]) continue;
                const y = Math.max(0, Math.min(47, 47 - Math.floor((codes[v] - low) * 47 / spread)));
                column[y >> 3] |= 1 << (y & 7);
            }
            for (let p = 0; p < 6; p++) {
                const page = new Uint8Array(screen.pages[2 + p]);
                page.set([column[p], 0, 0, 0], screen.x);
                screen.pages[2 + p] = page;
            }
            screen.x = screen.x < WIDTH - 4 ? screen.x + 1 : 0;
        };

        // Drawing lines: light column x from height a to b (0 = the top of the blue part, 47 the bottom).
        let canvas;
        function span(x, a, b) {
            if (a > b) [a, b] = [b, a];
            for (let p = a >> 3; p <= b >> 3; p++) {
                const top = p * 8;
                const lo = a > top ? a - top : 0, hi = b < top + 7 ? b - top : 7;
                canvas[p][x] |= (0xFF << lo) & (0xFF >> (7 - hi));
            }
        }

        screen.waves = function (samples, levels) {
            canvas = Array.from({length: 6}, () => new Uint8Array(WIDTH));
            for (let v = 0; v < 4; v++) {
                let last = -1;
                for (let i = 0; i < 30; i++) {
                    const y = 23 - Math.trunc((samples[v][i] - 128) * levels[v] * 23 / 31);
                    span(v * 32 + 1 + i, last < 0 ? y : last, y);
                    last = y;
                }
            }
            for (let p = 0; p < 6; p++) screen.pages[2 + p] = canvas[p];
        };

        screen.scope = function (before, latest) {
            let start = 0;
            for (let i = 0; i < 31; i++) {
                if (before[i] < 128 && 128 <= before[i + 1]) { start = i; break; }
            }
            const ys = [];
            for (let j = 0; j < 33; j++) {
                const k = start + j;
                const s = k < 32 ? before[k] : latest[k - 32];
                ys.push(Math.floor((255 - s) * 47 / 255));
            }
            canvas = Array.from({length: 6}, () => new Uint8Array(WIDTH));
            let last = ys[0];
            for (let x = 0; x < WIDTH; x++) {
                const j = x >> 2, f = x & 3;
                const y = Math.floor((ys[j] * (4 - f) + ys[j + 1] * f) / 4);
                span(x, last, y);
                last = y;
            }
            for (let p = 0; p < 6; p++) screen.pages[2 + p] = canvas[p];
        };

        screen.beat = function (code) {
            if (code && code !== STOP) screen.bright = 0xFF;
        };

        screen.fade = function () {
            screen.bright = Math.max(DIM, screen.bright - FADE);
        };

        return screen;
    }

    return {make};
})();

if (typeof module !== "undefined") module.exports = Oled;
