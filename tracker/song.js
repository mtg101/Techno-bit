// Techno:bit tracker: the song format (single/docs/song_format.md).
//
// A JavaScript copy of single/tools/compile_song.py, so the page and the PC agree on every song:
//   readText(text) -> song   reads and checks a song.py (errors give the line number)
//   pack(song)     -> bytes  the compiled song.bin, byte for byte what compile_song.py makes
//   writeText(song)-> text   the song as song.py, laid out like the examples
//
// A song is an object:
//   {title, by, message: [lines], bpm, speed, restart, order: [pattern numbers],
//    instruments: {number: {name, wave, volume, pitch, duty}},
//    patterns: {number: rows}}
// wave is [0, duty] (square), [1] triangle, [2] saw, [3] noise, or [4, points...] (drawn).
// volume, pitch and duty are envelopes: [numbers, where the loop starts or null], or null for none.
// A pattern is a list of rows; a row is 4 cells; a cell is null (empty) or [note, instrument, volume, effect]:
// note 0 = "...", 1-96 = C-0 to B-7, 97 = "==="; instrument 0 = ".."; volume null = "..."; effect null or "A04".

"use strict";

const Song = (function () {
    const TEXT_VERSION = 2;
    const PACKED_VERSION = 2;
    const MAGIC = "TBSONG";
    const VOICES = 4;
    const NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"];
    const STOP = 97;
    const WAVES = ["square", "triangle", "saw", "noise"];
    const DRAWN = 4;
    const ENVELOPES = [["volume", 0, 64], ["pitch", -48, 48], ["duty", 1, 99]];
    const PITCH_OFFSET = 64;
    const NO_LOOP = 255;
    const EFFECT_CHARS = "0123456789ABCDEF";
    const HAS_NOTE = 1, HAS_INSTRUMENT = 2, HAS_VOLUME = 4, HAS_EFFECT = 8;

    class SongError extends Error {}

    function isDigits(s) {
        return /^[0-9]+$/.test(s);
    }

    function two(n) {
        return (n < 10 ? "0" : "") + n;
    }

    function noteCode(text) {
        if (text === "...") return 0;
        if (text === "===") return STOP;
        if (text.length === 3 && NOTE_NAMES.includes(text.slice(0, 2)) && "01234567".includes(text[2])) {
            return NOTE_NAMES.indexOf(text.slice(0, 2)) + Number(text[2]) * 12 + 1;
        }
        return null;
    }

    function noteName(code) {
        if (code === 0) return "...";
        if (code === STOP) return "===";
        return NOTE_NAMES[(code - 1) % 12] + Math.floor((code - 1) / 12);
    }

    function number(text, low, high, what) {
        const digits = text.slice(0, 1) === "-" ? text.slice(1) : text;
        if (!isDigits(digits) || !(low <= Number(text) && Number(text) <= high)) {
            throw new SongError(what + " should be a number from " + low + " to " + high + ", not '" + text + "'");
        }
        return Number(text);
    }

    function envelope(parts, low, high, what) {
        const values = [];
        let loop = null;
        for (let part of parts) {
            if (part.startsWith("|")) {
                if (loop !== null) throw new SongError("only one | in an envelope");
                loop = values.length;
                part = part.slice(1);
                if (part === "") continue;
            }
            values.push(number(part, low, high, what));
        }
        if (!values.length) throw new SongError(what + " needs at least one number");
        if (values.length > 255) throw new SongError(what + " has more than 255 numbers");
        if (loop !== null && loop >= values.length) throw new SongError("a | needs numbers after it");
        return [values, loop];
    }

    function readText(text, filename) {
        filename = filename || "song.py";
        const lines = text.split("\n");
        const song = {title: "", by: "", message: [], bpm: 125, speed: 6, restart: 0, order: null,
                      instruments: {}, patterns: {}};
        const lineOf = {};
        let inside = false, first = true, pattern = null, instrument = null, lastRow = -1;
        for (let k = 0; k < lines.length; k++) {
            const n = k + 1;
            let line = lines[k];
            try {
                if (line.includes('"""')) {
                    if (inside) break;
                    inside = true;
                    continue;
                }
                if (!inside) continue;
                line = line.trim();
                if (line === "" || line[0] === "#") continue;
                const parts = line.split(/\s+/);
                const word = parts[0];
                if (!["instrument", "wave", "volume", "pitch", "duty"].includes(word)) instrument = null;
                if (first) {
                    if (parts[0] !== "TECHNOBIT" || parts[1] !== "SONG" || parts.length !== 3) {
                        throw new SongError("the first line should be TECHNOBIT SONG and a version number");
                    }
                    const version = number(parts[2], 1, 99, "the version");
                    if (version > TEXT_VERSION) throw new SongError("song format " + parts[2] + " is too new for this tracker");
                    if (version < TEXT_VERSION) {
                        throw new SongError("this is a version " + version + " song: version 2 changed how instruments " +
                                            "are written (see docs/song_format.md, Instruments)");
                    }
                    first = false;
                } else if (word === "title" || word === "by") {
                    song[word] = line.slice(word.length + 1);
                } else if (word === "message") {
                    song.message.push(line.slice(8));
                } else if (word === "bpm") {
                    song.bpm = number(parts[1] || "", 32, 255, "bpm");
                } else if (word === "speed") {
                    song.speed = number(parts[1] || "", 1, 31, "speed");
                } else if (word === "restart") {
                    song.restart = number(parts[1] || "", 0, 255, "restart");
                } else if (word === "order") {
                    song.order = parts.slice(1).map(p => number(p, 0, 255, "a pattern number"));
                } else if (word === "instrument") {
                    if (parts.length !== 3) throw new SongError("an instrument line is a number and a name: instrument 01 lead");
                    const num = number(parts[1], 1, 99, "an instrument number");
                    if (num in song.instruments) throw new SongError("instrument " + two(num) + " is written twice");
                    instrument = {name: parts[2], wave: null, volume: null, pitch: null, duty: null};
                    lineOf[num] = n;
                    song.instruments[num] = instrument;
                } else if (word === "wave") {
                    if (instrument === null) throw new SongError("a wave line belongs under an instrument line");
                    if (parts.length < 2) throw new SongError("which wave? square, triangle, saw, noise, or 2-32 numbers from 0 to 15");
                    if (parts[1] === "square") {
                        const duty = parts.length > 2 ? number(parts[2], 1, 99, "the duty") : 50;
                        if (parts.length > 3) throw new SongError("wave square takes one number: the duty");
                        instrument.wave = [0, duty];
                    } else if (WAVES.includes(parts[1])) {
                        if (parts.length > 2) throw new SongError("wave " + parts[1] + " takes no numbers");
                        instrument.wave = [WAVES.indexOf(parts[1])];
                    } else {
                        if (!isDigits(parts[1])) {
                            throw new SongError("there's no wave called '" + parts[1] + "': square, triangle, saw, noise, " +
                                                "or 2-32 numbers from 0 to 15");
                        }
                        const points = parts.slice(1).map(p => number(p, 0, 15, "a point of a drawn wave"));
                        if (points.length < 2 || points.length > 32) {
                            throw new SongError("a drawn wave has 2 to 32 numbers, not " + points.length);
                        }
                        instrument.wave = [DRAWN].concat(points);
                    }
                } else if (word === "volume" || word === "pitch" || word === "duty") {
                    if (instrument === null) throw new SongError("a " + word + " line belongs under an instrument line");
                    const [, low, high] = ENVELOPES.find(e => e[0] === word);
                    instrument[word] = envelope(parts.slice(1), low, high, word);
                } else if (word === "pattern") {
                    let rows = 64;
                    for (const setting of parts.slice(2)) {
                        if (setting.startsWith("rows=")) rows = number(setting.slice(5), 1, 256, "rows");
                        else throw new SongError("unknown pattern setting '" + setting + "'");
                    }
                    const num = number(parts[1] || "", 0, 255, "a pattern number");
                    if (num in song.patterns) throw new SongError("pattern " + two(num) + " is written twice");
                    pattern = [];
                    for (let r = 0; r < rows; r++) pattern.push([null, null, null, null]);
                    song.patterns[num] = pattern;
                    lastRow = -1;
                } else if (isDigits(word)) {
                    if (pattern === null) throw new SongError("a row before any 'pattern' line");
                    const row = Number(word);
                    if (row >= pattern.length) throw new SongError("row " + row + " is past the end of the pattern (" + pattern.length + " rows)");
                    if (row <= lastRow) throw new SongError("row " + row + " comes after row " + lastRow + ": rows go in order");
                    lastRow = row;
                    if (parts.length !== 1 + VOICES * 4) {
                        throw new SongError("a row is its number and 4 cells of 4 parts: " + parts.length + " parts here, not " + (1 + VOICES * 4));
                    }
                    for (let v = 0; v < VOICES; v++) {
                        const [note, inst, vol, effect] = parts.slice(1 + v * 4, 5 + v * 4);
                        const cell = [0, 0, null, null];
                        cell[0] = noteCode(note);
                        if (cell[0] === null) throw new SongError("'" + note + "' isn't a note (like C-4 or C#4, C-0 to B-7), ... or ===");
                        if (inst !== "..") {
                            cell[1] = number(inst, 1, 99, "an instrument");
                            if (!(cell[1] in song.instruments)) throw new SongError("instrument " + inst + " isn't defined (above the patterns)");
                        }
                        if (vol !== "...") {
                            if (vol[0] !== "v") throw new SongError("a volume is written v00 to v64, not '" + vol + "'");
                            cell[2] = number(vol.slice(1), 0, 64, "a volume");
                        }
                        if (effect !== "...") {
                            if (effect.length !== 3 || [...effect].some(c => !EFFECT_CHARS.includes(c))) {
                                throw new SongError("an effect is a character 0-F then two hex digits, not '" + effect + "'");
                            }
                            cell[3] = effect;
                        }
                        pattern[row][v] = cell;
                    }
                } else {
                    throw new SongError("I don't know what '" + word + "' means");
                }
            } catch (e) {
                if (e instanceof SongError) throw new SongError(filename + ", line " + n + ": " + e.message);
                throw e;
            }
        }
        if (first) throw new SongError(filename + ": no song found between the triple quotes");
        for (const num of Object.keys(song.instruments)) {
            const inst = song.instruments[num];
            const where = filename + ", line " + lineOf[num] + ": instrument " + two(Number(num));
            if (inst.wave === null) throw new SongError(where + " has no wave line");
            if (inst.duty && inst.wave[0] !== 0) throw new SongError(where + " has a duty line, but only wave square has a duty");
        }
        if (!song.order || !song.order.length) throw new SongError(filename + ": no order list");
        for (const p of song.order) {
            if (!(p in song.patterns)) throw new SongError(filename + ": the order list plays pattern " + two(p) + ", which isn't written");
        }
        if (song.restart >= song.order.length) {
            throw new SongError(filename + ": restart " + song.restart + " is past the end of the order list");
        }
        return song;
    }

    function utf8(text) {
        return Array.from(new TextEncoder().encode(text));
    }

    function packedText(text) {
        const data = utf8(text);
        if (data.length > 255) throw new SongError("too long (255 bytes at most): " + text.slice(0, 30) + "...");
        return [data.length].concat(data);
    }

    function sortedKeys(obj) {
        return Object.keys(obj).map(Number).sort((a, b) => a - b);
    }

    function pack(song) {
        const out = utf8(MAGIC);
        out.push(PACKED_VERSION, song.bpm, song.speed, song.restart, song.order.length);
        out.push(...song.order);
        out.push(...packedText(song.title), ...packedText(song.by));
        out.push(song.message.length);
        for (const line of song.message) out.push(...packedText(line));
        const insts = sortedKeys(song.instruments);
        out.push(insts.length);
        for (const num of insts) {
            const inst = song.instruments[num];
            out.push(num);
            const wave = inst.wave;
            out.push(wave[0]);
            if (wave[0] === 0) out.push(wave[1]);
            else if (wave[0] === DRAWN) out.push(wave.length - 1, ...wave.slice(1));
            for (const [name] of ENVELOPES) {
                const env = inst[name];
                if (env === null || env === undefined) {
                    out.push(0);
                    continue;
                }
                const [values, loop] = env;
                out.push(values.length, loop === null ? NO_LOOP : loop);
                for (const v of values) out.push(name === "pitch" ? v + PITCH_OFFSET : v);
            }
        }
        const pats = sortedKeys(song.patterns);
        out.push(pats.length);
        for (const num of pats) {
            const rows = song.patterns[num];
            out.push(num, rows.length - 1);
            for (const row of rows) {
                for (const cell of row) {
                    if (cell === null) {
                        out.push(0);
                        continue;
                    }
                    const [note, inst, vol, effect] = cell;
                    let flags = 0;
                    if (note) flags |= HAS_NOTE;
                    if (inst) flags |= HAS_INSTRUMENT;
                    if (vol !== null) flags |= HAS_VOLUME;
                    if (effect) flags |= HAS_EFFECT;
                    out.push(flags);
                    if (note) out.push(note);
                    if (inst) out.push(inst);
                    if (vol !== null) out.push(vol);
                    if (effect) out.push(EFFECT_CHARS.indexOf(effect[0]) + 1, parseInt(effect.slice(1), 16));
                }
            }
        }
        return Uint8Array.from(out);
    }

    // --- Writing a song as text (song.py) ---

    function envelopeText(env) {
        const [values, loop] = env;
        return values.map((v, i) => (i === loop ? "| " : "") + v).join(" ");
    }

    function waveText(wave) {
        if (wave[0] === 0) return "square " + wave[1];
        if (wave[0] === DRAWN) return wave.slice(1).join(" ");
        return WAVES[wave[0]];
    }

    function cellText(cell) {
        if (cell === null) cell = [0, 0, null, null];
        const [note, inst, vol, effect] = cell;
        return noteName(note) + " " + (inst ? two(inst) : "..") + " " + (vol === null ? "..." : "v" + two(vol)) +
            " " + (effect || "...");
    }

    function isEmptyCell(cell) {
        return cell === null || (!cell[0] && !cell[1] && cell[2] === null && !cell[3]);
    }

    function writeText(song) {
        const out = [];
        out.push("# A Techno:bit song" + (song.title ? ": " + song.title : "") + ", made with the Techno:bit tracker.");
        out.push("# The song is the text between the triple quotes; the format is in docs/song_format.md. For the micro:bit,");
        out.push("# compile it into song.bin (from the single/ folder): python tools/compile_song.py this_file.py song.bin");
        out.push('SONG = """');
        out.push("TECHNOBIT SONG " + TEXT_VERSION);
        if (song.title) out.push("title " + song.title);
        if (song.by) out.push("by " + song.by);
        for (const line of song.message) out.push("message " + line);
        out.push("bpm " + song.bpm);
        out.push("speed " + song.speed);
        out.push("");
        for (const num of sortedKeys(song.instruments)) {
            const inst = song.instruments[num];
            out.push("instrument " + two(num) + " " + inst.name);
            out.push("  wave " + waveText(inst.wave));
            for (const [name] of ENVELOPES) {
                if (inst[name]) out.push("  " + name + " " + envelopeText(inst[name]));
            }
        }
        out.push("");
        out.push("order " + song.order.map(two).join(" "));
        out.push("restart " + two(song.restart));
        for (const num of sortedKeys(song.patterns)) {
            const rows = song.patterns[num];
            out.push("");
            out.push("pattern " + two(num) + " rows=" + rows.length);
            rows.forEach((row, r) => {
                out.push((r < 10 ? "0" : "") + r + "  " + row.map(cellText).join("  "));
            });
        }
        out.push('"""');
        out.push("");
        return out.join("\n");
    }

    return {readText, pack, writeText, noteName, noteCode, SongError, isEmptyCell, cellText,
            envelope, envelopeText, waveText, two,
            VOICES, STOP, DRAWN, WAVES, ENVELOPES, EFFECT_CHARS, NOTE_NAMES};
})();

if (typeof module !== "undefined") module.exports = Song;
