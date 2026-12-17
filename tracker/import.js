// Techno:bit tracker: importing other trackers' songs: the music (the notes, patterns, order list, speed, volumes
// and the effects we have), and a stand-in from our instruments for each of its samples. A sample is a recording,
// which the micro:bit can't play, so for each one the page guesses one of our instruments (from its name, or from
// the sound itself), and measures the sample's pitch, so our instrument plays in the same octave.
//
// Two file types:
//   .mod  ProTracker (Amiga, 1987 on): 4 channels (some have 6, 8 or more), 31 samples, 64-row patterns.
//   .xm   FastTracker 2 (PC, 1994 on): up to 32 channels, instruments made of samples, patterns of 1-256 rows.
// Both are read into one shape (a "module"), then toSong() turns the channels picked into our 4 tracks.
//
// Our notes are XM's notes: 1 is C-0, 49 is C-4, 96 is B-7, 97 is === (XM's "key off"). A note's pitch in a
// tracker depends on its sample (how it was recorded), so a note can sound higher or lower than its name: the
// pitch measured from the sample says how many semitones to move that instrument's notes (its "shift").

"use strict";

const Importer = (() => {
    class ImportError extends Error {}

    const text = (bytes, at, length) => {
        let s = "";
        for (let i = at; i < at + length && bytes[i]; i++) s += bytes[i] >= 32 && bytes[i] < 127 ? String.fromCharCode(bytes[i]) : " ";
        return s.trim();
    };

    // A cell as read: note (0 none, 1-96, 97 key off), instrument (0 none), volume column (XM: 0 none), effect, amount.
    const blank = () => ({note: 0, inst: 0, vol: 0, fx: 0, param: 0});

    // --- ProTracker .mod ---

    // The signature at byte 1080 says how many channels.
    function modChannels(sig) {
        if (["M.K.", "M!K!", "FLT4", "4CHN"].includes(sig)) return 4;
        if (["FLT8", "OCTA", "CD81"].includes(sig)) return 8;
        let m = /^(\d)CHN$/.exec(sig);
        if (m) return Number(m[1]);
        m = /^(\d\d)C[HN]$/.exec(sig);
        if (m) return Number(m[1]);
        return 0;
    }

    function readMod(bytes) {
        if (bytes.length < 1084) throw new ImportError("too short to be a .mod");
        const sig = String.fromCharCode(bytes[1080], bytes[1081], bytes[1082], bytes[1083]);
        const channels = modChannels(sig);
        if (!channels) throw new ImportError("not a .mod we can read (an old 15-sample one, or not a .mod at all)");
        const word = at => (bytes[at] << 8) | bytes[at + 1];
        const instruments = {};
        for (let s = 0; s < 31; s++) {
            const at = 20 + s * 30;
            const length = word(at + 22) * 2;
            if (!length) continue;
            const finetune = bytes[at + 24] & 15;   // eighths of a semitone, -8 to 7
            instruments[s + 1] = {name: text(bytes, at, 22), volume: Math.min(bytes[at + 25], 64),
                                  samples: [{length, loopStart: word(at + 26) * 2, loopLength: word(at + 28) * 2 > 2 ? word(at + 28) * 2 : 0,
                                             bits: 8, finetune: (finetune > 7 ? finetune - 16 : finetune) * 16, relativeNote: 0}]};
        }
        const length = bytes[950];
        const order = Array.from(bytes.subarray(952, 952 + Math.max(1, Math.min(length, 128))));
        let count = 0;
        for (let i = 0; i < 128; i++) count = Math.max(count, bytes[952 + i] + 1);   // ProTracker counts all 128
        const patterns = {};
        let at = 1084;
        for (let p = 0; p < count; p++) {
            const rows = [];
            for (let r = 0; r < 64; r++) {
                const row = [];
                for (let c = 0; c < channels; c++, at += 4) {
                    const cell = blank();
                    if (at + 3 < bytes.length) {
                        const b0 = bytes[at], b1 = bytes[at + 1], b2 = bytes[at + 2];
                        const period = ((b0 & 0x0F) << 8) | b1;
                        // ProTracker's C-2 (period 428) plays a sample as fast as XM's C-4: so C-2 becomes C-4.
                        if (period) cell.note = Math.round(12 * Math.log2(428 / period)) + 49;
                        cell.inst = (b0 & 0xF0) | (b2 >> 4);
                        cell.fx = b2 & 0x0F;
                        cell.param = bytes[at + 3];
                    }
                    row.push(cell);
                }
                rows.push(row);
            }
            patterns[p] = rows;
        }
        // Sample data follows the patterns, one sample after another (8-bit): stage 2 plays them.
        for (const s of Object.keys(instruments).map(Number).sort((a, b) => a - b)) {
            instruments[s].samples[0].dataAt = at;
            at += instruments[s].samples[0].length;
        }
        const restart = bytes[951] < order.length ? bytes[951] : 0;
        return {format: "MOD", title: text(bytes, 0, 20), channels, speed: 6, bpm: 125, order, restart, patterns, instruments};
    }

    // --- FastTracker 2 .xm ---

    function readXm(bytes) {
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const u16 = at => view.getUint16(at, true), u32 = at => view.getUint32(at, true);
        if (u16(58) < 0x0104) throw new ImportError("an old .xm (version " + u16(58).toString(16) + "): save it again in a newer tracker");
        const headerSize = u32(60);
        const length = u16(64), channels = u16(68), patternCount = u16(70), instrumentCount = u16(72);
        if (!channels || channels > 64) throw new ImportError("this .xm says it has " + channels + " channels");
        const order = Array.from(bytes.subarray(80, 80 + Math.max(1, Math.min(length, 256))));
        let at = 60 + headerSize;
        const patterns = {};
        for (let p = 0; p < patternCount; p++) {
            const headerLength = u32(at), rows = u16(at + 5), size = u16(at + 7);
            at += headerLength;
            const cells = [];
            let i = at;
            for (let r = 0; r < rows; r++) {
                const row = [];
                for (let c = 0; c < channels; c++) {
                    const cell = blank();
                    if (size) {   // a pattern of size 0 is empty
                        const b = bytes[i++];
                        if (b & 0x80) {   // packed: the bits say which parts follow
                            if (b & 1) cell.note = bytes[i++];
                            if (b & 2) cell.inst = bytes[i++];
                            if (b & 4) cell.vol = bytes[i++];
                            if (b & 8) cell.fx = bytes[i++];
                            if (b & 16) cell.param = bytes[i++];
                        } else {
                            cell.note = b;
                            cell.inst = bytes[i++];
                            cell.vol = bytes[i++];
                            cell.fx = bytes[i++];
                            cell.param = bytes[i++];
                        }
                    }
                    row.push(cell);
                }
                cells.push(row);
            }
            patterns[p] = cells;
            at += size;
        }
        const instruments = {};
        for (let n = 1; n <= instrumentCount && at + 29 <= bytes.length; n++) {
            const size = u32(at), sampleCount = u16(at + 27);
            const inst = {name: text(bytes, at + 4, 22), samples: [], keymap: null, volume: 64};
            if (sampleCount) {
                const sampleHeader = u32(at + 29);
                inst.keymap = Array.from(bytes.subarray(at + 33, at + 33 + 96));
                at += size;
                for (let s = 0; s < sampleCount; s++, at += sampleHeader) {
                    const type = bytes[at + 14];
                    inst.samples.push({length: u32(at), loopStart: u32(at + 4), loopLength: type & 3 ? u32(at + 8) : 0,
                                       volume: Math.min(bytes[at + 12], 64), bits: type & 16 ? 16 : 8, delta: true,
                                       finetune: view.getInt8(at + 13), relativeNote: view.getInt8(at + 16),
                                       name: text(bytes, at + 18, 22)});
                }
                for (const s of inst.samples) {   // the sample data, one after another (stage 2 plays them)
                    s.dataAt = at;
                    at += s.length;
                }
                inst.volume = inst.samples.length ? inst.samples[0].volume : 64;
            } else {
                at += size;
            }
            if (inst.samples.length) instruments[n] = inst;
            else if (inst.name) instruments[n] = inst;
        }
        return {format: "XM", title: text(bytes, 17, 20), channels, speed: u16(76) || 6, bpm: u16(78) || 125,
                order, restart: u16(66) < order.length ? u16(66) : 0, patterns, instruments};
    }

    function read(bytes, filename) {
        let module;
        if (bytes.length > 60 && text(bytes, 0, 17) === "Extended Module:") module = readXm(bytes);
        else if (/\.xm$/i.test(filename || "")) throw new ImportError("this .xm doesn't start the way .xm files do");
        else module = readMod(bytes);
        module.bytes = bytes;   // kept for the samples' sounds
        return module;
    }

    // How many notes each channel plays in the patterns the order list uses: the page ticks the 4 busiest.
    function busy(module) {
        const counts = new Array(module.channels).fill(0);
        for (const p of new Set(module.order)) {
            for (const row of module.patterns[p] || []) row.forEach((cell, c) => { if (cell.note >= 1 && cell.note <= 96) counts[c]++; });
        }
        return counts;
    }

    function busiest(module) {
        const counts = busy(module);
        return counts.map((n, c) => c).sort((a, b) => counts[b] - counts[a] || a - b).slice(0, 4).sort((a, b) => a - b);
    }

    // --- The samples: their sound, pitch, and a stand-in from our instruments ---

    // The instruments the picked channels play, each with how many notes and the note it plays most.
    function instrumentsUsed(module, picked) {
        const notes = {};
        for (const p of new Set(module.order.slice(0, 255))) {
            for (const c of picked) {
                let current = 0;   // a note without an instrument number plays the channel's last one
                for (const row of module.patterns[p] || []) {
                    const cell = row[c];
                    if (cell.inst) current = cell.inst;
                    if (!current) continue;
                    notes[current] = notes[current] || {};
                    if (cell.note >= 1 && cell.note <= 120) notes[current][cell.note] = (notes[current][cell.note] || 0) + 1;
                }
            }
        }
        return Object.keys(notes).map(Number).sort((a, b) => a - b).map(n => {
            const counts = notes[n];
            const total = Object.values(counts).reduce((a, b) => a + b, 0);
            let most = 49;
            for (const note in counts) if (counts[note] > (counts[most] || 0)) most = Number(note);
            const inst = module.instruments[n];
            return {number: n, name: inst ? inst.name : "", notes: total, mostNote: most};
        });
    }

    // The sample an instrument plays for a note (an XM instrument picks one by note).
    function sampleFor(inst, note) {
        if (!inst || !inst.samples.length) return null;
        if (inst.keymap && note >= 1 && note <= 96 && inst.samples[inst.keymap[note - 1]]) return inst.samples[inst.keymap[note - 1]];
        return inst.samples[0];
    }

    // A sample's sound, as numbers from -1 to 1. A .mod's are plain 8-bit; an .xm's store each sample as the
    // change from the one before ("delta"), 8 or 16 bits. Loop start and length come back in samples.
    function samplePcm(module, sample) {
        const bytes = module.bytes, size = sample.bits === 16 ? 2 : 1;
        const count = Math.max(0, Math.min(Math.floor(sample.length / size), Math.floor((bytes.length - sample.dataAt) / size)));
        const pcm = new Float32Array(count);
        let old = 0;
        for (let i = 0; i < count; i++) {
            const at = sample.dataAt + i * size;
            let v = size === 2 ? (bytes[at] | (bytes[at + 1] << 8)) : bytes[at];
            if (size === 2 && v >= 32768) v -= 65536;
            if (size === 1 && v >= 128) v -= 256;
            if (sample.delta) {
                old = size === 2 ? ((old + v + 32768) & 65535) - 32768 : ((old + v + 128) & 255) - 128;
                v = old;
            }
            pcm[i] = v / (size === 2 ? 32768 : 128);
        }
        return {pcm, loopStart: Math.floor(sample.loopStart / size), loopLength: Math.floor(sample.loopLength / size)};
    }

    // How many samples a second the tracker plays a sample at, for a note (our numbering, C-4 = 49). ProTracker
    // plays its C-2 (our C-4) at 7093789.2 / (2 x 428) = 8287 a second; FastTracker 2 plays C-4 at 8363,
    // moved by the sample's relative note and finetune (1/128ths of a semitone).
    function sampleRate(module, sample, note) {
        const c4 = module.format === "MOD" ? 7093789.2 / 856 : 8363;
        return c4 * Math.pow(2, (note - 49 + (sample.relativeNote || 0) + (sample.finetune || 0) / 128) / 12);
    }

    // The note's pitch in Hz, as our player plays it: A-4 (58) is 440.
    const noteHz = note => 440 * Math.pow(2, (note - 58) / 12);

    // A sample's own pitch: how many samples one cycle of its wave takes (0 if it hasn't one: noise, a drum).
    // The "YIN" way: for each possible cycle length, how different the sound is from itself that far on; the
    // first length where it's nearly the same is the cycle. The part measured: the loop (gone round a few times),
    // or the middle of a long sample.
    function samplePeriod(pcm, loopStart, loopLength) {
        let x;
        if (loopLength >= 16) {
            const loop = pcm.subarray(loopStart, loopStart + loopLength);
            x = new Float32Array(Math.min(4096, loop.length * Math.ceil(2048 / loop.length + 1)));
            for (let i = 0; i < x.length; i++) x[i] = loop[i % loop.length];
        } else if (pcm.length >= 1024) {
            const middle = Math.floor(pcm.length / 3);
            x = pcm.subarray(middle, Math.min(pcm.length, middle + 2048));
        } else {
            return 0;
        }
        const maxLag = Math.min(1024, Math.floor(x.length / 2)), window = x.length - maxLag;
        const d = new Float32Array(maxLag + 1);
        let sum = 0;
        for (let lag = 1; lag <= maxLag; lag++) {
            let diff = 0;
            for (let i = 0; i < window; i++) { const e = x[i] - x[i + lag]; diff += e * e; }
            sum += diff;
            d[lag] = sum ? diff * lag / sum : 1;   // compared with the average so far: near 0 = the cycle
        }
        for (let lag = 4; lag < maxLag; lag++) {
            if (d[lag] < 0.15) {
                while (lag + 1 <= maxLag && d[lag + 1] < d[lag]) lag++;
                // between whole samples: fit a curve through the dip, for a pitch closer than a whole sample
                const a = d[lag - 1], b = d[lag], c = lag + 1 <= maxLag ? d[lag + 1] : b;
                const bend = a - 2 * b + c;
                return lag + (bend > 0 ? (a - c) / (2 * bend) : 0);
            }
        }
        return 0;
    }

    // Words in sample names, and the stand-in each suggests (first match wins: "bass drum" is a kick, not a bass).
    const NAME_GUESSES = [
        [/kick|bass ?drum|bassdr|\bbd\b|\bbd\d|bdrum|\bkik/, "kick"], [/snare|\bsd\b|\bsd\d|\bsnr/, "snare"],
        [/open ?h|\bohh?\b|\boh\d/, "openhat"], [/hat|\bhh|\bch\b|\bch\d/, "hat"], [/crash|cymb|\bride|\bcym/, "crash"],
        [/clap|\bcp\b/, "clap"], [/\btom/, "tom"], [/cowbell|\bcow/, "cowbell"], [/\brim/, "rim"], [/shak|maraca/, "shaker"],
        [/bass|\bbas\b|\bbs\b/, "bass"], [/piano|\bpno|\bkeys/, "piano"], [/string|\bpad|choir|\bstr\b|\bstrs/, "strings"],
        [/organ/, "organ"], [/flute/, "flute"], [/guitar|\bgtr|\bgit\b/, "guitar"], [/trump|brass|horn/, "trumpet"],
        [/bell/, "bell"], [/chord/, "majorchord"], [/lead|synth|\bsaw|square|\bsqr/, "lead"],
    ];
    const DRUMS = ["kick", "snare", "hat", "openhat", "clap", "crash", "tom", "cowbell", "rim", "shaker"];

    // A stand-in for one of the module's instruments: {kind (one of our instruments' names), drum (play its
    // notes as C-4), shift (semitones to move its notes), hz (the sample's measured pitch at its most-used note,
    // 0 if none), why (in words)}.
    function guess(module, number, mostNote) {
        const inst = module.instruments[number];
        const sample = sampleFor(inst, mostNote);
        const name = ((inst && inst.name) || "") + " " + ((sample && sample.name) || "");
        let kind = null, why = "";
        for (const [pattern, k] of NAME_GUESSES) {
            if (pattern.test(name.toLowerCase())) { kind = k; why = 'its name ("' + name.trim() + '")'; break; }
        }
        let hz = 0, seconds = 0, crossings = 0, loops = false;
        if (sample && sample.length && sample.dataAt !== undefined) {
            const {pcm, loopStart, loopLength} = samplePcm(module, sample);
            const rate = sampleRate(module, sample, mostNote);
            seconds = pcm.length / rate;
            loops = loopLength >= 16;
            // How often the sound crosses zero in its first tenth of a second: noise (hats, snares) crosses often.
            const n = Math.min(pcm.length, Math.max(16, Math.round(rate / 10)));
            let flips = 0;
            for (let i = 1; i < n; i++) if ((pcm[i] >= 0) !== (pcm[i - 1] >= 0)) flips++;
            crossings = n > 1 ? flips * rate / n : 0;   // a second
            const period = samplePeriod(pcm, loopStart, loopLength);
            if (period) hz = rate / period;
        }
        if (!kind) {
            if (!loops && seconds > 0 && seconds < 0.5) {
                kind = crossings > 2500 ? (seconds < 0.2 ? "hat" : "snare") : crossings > 700 ? "snare" : "kick";
                why = "a short sound that doesn't loop: a drum";
            } else if (!loops && seconds >= 0.5 && crossings > 2500 && !hz) {
                kind = "crash";
                why = "a long noise";
            } else {
                kind = (hz || noteHz(mostNote)) < 180 ? "bass" : "lead";
                why = loops ? "it loops: a tuned sound" : "a long tuned sound";
            }
        }
        const drum = DRUMS.includes(kind);
        let shift = 0;
        if (!drum && hz) shift = Math.max(-24, Math.min(24, Math.round(12 * Math.log2(hz / noteHz(mostNote)))));
        return {kind, drum, shift, hz: Math.round(hz * 10) / 10, why};
    }

    // --- Into our song ---

    const hex = n => n.toString(16).toUpperCase().padStart(2, "0");
    const DROPPED_NAMES = {
        4: "vibrato (4xx)", 7: "tremolo (7xx)", 8: "panning (8xx)", 9: "sample offset (9xx)",
        0xE1: "fine pitch slide up (E1x)", 0xE2: "fine pitch slide down (E2x)", 0xE3: "glissando (E3x)",
        0xE4: "vibrato shape (E4x)", 0xE5: "finetune (E5x)", 0xE6: "pattern loop (E6x)", 0xE7: "tremolo shape (E7x)",
        0xE8: "panning (E8x)", 0xE9: "retrigger (E9x)", 0xEA: "fine volume slide up (EAx)",
        0xEB: "fine volume slide down (EBx)", 0xEE: "pattern delay (EEx)", 0xEF: "invert loop (EFx)",
        16: "global volume (Gxx)", 17: "global volume slide (Hxx)", 20: "key off (Kxx)", 21: "envelope position (Lxx)",
        25: "panning slide (Pxx)", 27: "retrigger (Rxx)", 29: "tremor (Txx)", 33: "extra fine pitch slide (Xxx)",
    };

    // The sample a note plays on an instrument (XM instruments pick one by note), for its volume.
    function sampleVolume(inst, note) {
        if (!inst) return 64;
        if (inst.keymap && note >= 1 && note <= 96 && inst.samples[inst.keymap[note - 1]]) return inst.samples[inst.keymap[note - 1]].volume;
        return inst.volume;
    }

    // Our instrument names are one word: letters, digits, _ - and . only.
    function instrumentName(name) {
        return (name || "").replace(/\s+/g, "_").replace(/[^A-Za-z0-9_.-]/g, "").slice(0, 16).replace(/^[_.-]+|[_.-]+$/g, "");
    }

    // The module's channels `picked` (up to 4) as our song, and a report of what didn't come across. `choices`
    // (optional): for each module instrument number, {inst (our instrument, or null for a plain square), shift
    // (semitones to move its notes), drum (play its notes as C-4), standin (its name, for the report)}.
    function toSong(module, picked, choices) {
        choices = choices || {};
        const report = {dropped: {}, notesMoved: 0, channelsLeft: [], renumbered: false, orderCut: 0};
        const drop = what => { report.dropped[what] = (report.dropped[what] || 0) + 1; };
        const counts = busy(module);
        for (let c = 0; c < module.channels; c++) if (!picked.includes(c) && counts[c]) report.channelsLeft.push({channel: c + 1, notes: counts[c]});

        // Instruments: the numbers the picked channels use. Kept as they are if they fit in 01-99.
        const used = new Set();
        const order = module.order.slice(0, 255);
        report.orderCut = module.order.length - order.length;
        const patternNumbers = [...new Set(order)].sort((a, b) => a - b);
        for (const p of patternNumbers) {
            for (const row of module.patterns[p] || []) for (const c of picked) if (row[c].inst) used.add(row[c].inst);
        }
        const usedList = [...used].sort((a, b) => a - b);
        const numberOf = {};
        report.renumbered = usedList.length && usedList[usedList.length - 1] > 99;
        usedList.forEach((n, i) => { numberOf[n] = report.renumbered ? i + 1 : n; });
        if (usedList.length > 99) throw new ImportError("these channels use " + usedList.length + " instruments: a song can have 99");

        // Names: the sample's own, unless it has none or shares it with another (some songs use the names for
        // a credit or a message): then the stand-in's ("kick"). A name already taken gets a number: kick2.
        const ownNames = usedList.map(n => instrumentName(module.instruments[n] && module.instruments[n].name));
        const taken = new Set();
        const instruments = {};
        report.standins = [];
        usedList.forEach((n, i) => {
            const from = module.instruments[n], choice = choices[n];
            const own = ownNames[i], shared = ownNames.filter(name => name === own).length > 1;
            let name = own && !shared ? own : choice ? choice.standin || "square" : own || "sample" + String(n).padStart(2, "0");
            const base = name;
            for (let k = 2; taken.has(name); k++) name = base.slice(0, 16 - String(k).length) + k;
            taken.add(name);
            const inst = choice && choice.inst ? JSON.parse(JSON.stringify(choice.inst)) : {wave: [0, 50], volume: null, pitch: null, duty: null};
            instruments[numberOf[n]] = Object.assign(inst, {name});
            if (choice) report.standins.push({number: numberOf[n], name, standin: choice.standin || "square", shift: choice.shift || 0, drum: !!choice.drum});
        });

        const patterns = {};
        for (const p of patternNumbers) {
            const rows = module.patterns[p] || Array.from({length: 64}, () => Array.from({length: module.channels}, blank));
            const ours = rows.slice(0, 256).map(() => [null, null, null, null]);
            picked.forEach((c, v) => {
                let known = null;   // the channel's volume, while we know it (a slide makes it unknown)
                let current = 0;    // the channel's instrument (in the module's numbers)
                rows.slice(0, 256).forEach((row, r) => {
                    const cell = row[c];
                    let note = 0, inst = 0, vol = null, fx = null;
                    if (cell.inst) current = cell.inst;
                    // The note, moved by its instrument's shift, or as C-4 for a drum
                    const choice = choices[current];
                    if (cell.note === 97) note = 97;
                    else if (cell.note >= 1 && (module.format === "MOD" || cell.note <= 96)) {
                        note = choice && choice.drum ? 49 : cell.note + (choice && choice.shift || 0);
                        while (note > 96) { note -= 12; report.notesMoved++; }
                        while (note < 1) { note += 12; report.notesMoved++; }
                    }
                    if (cell.inst && note !== 97) inst = numberOf[cell.inst] || 0;
                    // The volume column (XM): 0x10-0x50 sets the volume; 0x6y and 0x7x slide it (as Axy below).
                    let volSlide = null;
                    if (cell.vol >= 0x10 && cell.vol <= 0x50) vol = cell.vol - 0x10;
                    else if (cell.vol >= 0x60 && cell.vol <= 0x6F) volSlide = "A0" + (cell.vol & 15).toString(16).toUpperCase();
                    else if (cell.vol >= 0x70 && cell.vol <= 0x7F) volSlide = "A" + (cell.vol & 15).toString(16).toUpperCase() + "0";
                    else if (cell.vol) drop("a volume column effect (vibrato, panning or slide)");
                    // The effect
                    const t = cell.fx, a = cell.param;
                    if (t === 0 && a) fx = "0" + hex(a);
                    else if (t === 1 || t === 2 || t === 3) fx = t + hex(a);   // pitch slides: kept for later
                    else if (t === 5 || t === 6) { fx = "A" + hex(a); drop(t === 5 ? "the slide in 5xy (kept its volume slide)" : "the vibrato in 6xy (kept its volume slide)"); }
                    else if (t === 0xA || t === 0xB || t === 0xD) fx = "ABCDEF"[t - 10] + hex(a);
                    else if (t === 0xC) fx = "C" + hex(Math.min(a, 64));
                    else if (t === 0xE && (a >> 4 === 0xC || a >> 4 === 0xD)) fx = "E" + hex(a);
                    else if (t === 0xF) { if (a) fx = "F" + hex(a); }
                    else if (t === 0xE) drop(DROPPED_NAMES[0xE0 + (a >> 4)] || "an E effect (E" + (a >> 4).toString(16).toUpperCase() + "x)");
                    else if (t) drop(DROPPED_NAMES[t] || "effect " + (t < 36 ? t.toString(36).toUpperCase() : t));
                    if (volSlide) {
                        if (fx === null) fx = volSlide;
                        else drop("a volume column slide (the cell already had an effect)");
                    }
                    // Volumes the original plays that our player wouldn't: a note with its instrument starts at the
                    // sample's own volume; an instrument alone sets it; a note alone keeps the channel's volume.
                    const setsVolume = vol !== null || (fx && fx[0] === "C");
                    if (cell.inst && note !== 97 && !setsVolume) {
                        const v0 = sampleVolume(module.instruments[cell.inst], cell.note);
                        if (v0 < 64 || !(note >= 1 && note <= 96)) vol = v0;
                    } else if (note >= 1 && note <= 96 && !setsVolume && known !== null && known < 64) {
                        vol = known;
                    }
                    if (vol !== null) known = vol;
                    else if (note >= 1 && note <= 96 && cell.inst) known = 64;
                    if (fx && fx[0] === "C") known = parseInt(fx.slice(1), 16);
                    if (fx && fx[0] === "A") known = null;
                    if (note || inst || vol !== null || fx) ours[r][v] = [note, inst, vol, fx];
                });
            });
            patterns[p] = ours;
        }
        const song = {title: (module.title || "").slice(0, 60), by: "", message: [], bpm: Math.max(32, Math.min(255, module.bpm)),
                      speed: Math.max(1, Math.min(31, module.speed)), restart: module.restart < order.length ? module.restart : 0,
                      order, instruments, patterns};
        return {song, report};
    }

    // The report in words, a line each.
    function reportLines(report) {
        const lines = [];
        if (report.channelsLeft.length) {
            lines.push("Channels left out: " + report.channelsLeft.map(c => c.channel + " (" + c.notes + (c.notes === 1 ? " note)" : " notes)")).join(", ") + ".");
        }
        const dropped = Object.entries(report.dropped).sort((a, b) => b[1] - a[1]);
        if (dropped.length) lines.push("Effects we don't have, left out: " + dropped.map(([what, n]) => what + " ×" + n).join(", ") + ".");
        if (report.standins && report.standins.length) {
            lines.push("Instruments: " + report.standins.map(s => s.name + (s.name.replace(/\d+$/, "") === s.standin ? "" : " is " + s.standin) +
                (s.drum ? " (on C-4)" : s.shift ? " (" + (s.shift > 0 ? "+" : "") + s.shift + ")" : "")).join(", ") + ".");
        }
        if (report.notesMoved) lines.push(report.notesMoved + " notes were outside C-0 to B-7: moved an octave in.");
        if (report.renumbered) lines.push("The instruments are numbered from 01 (the file's numbers went past 99).");
        if (report.orderCut) lines.push("The order list was cut to 255 positions (" + report.orderCut + " left out).");
        if (!lines.length) lines.push("Everything came across.");
        return lines;
    }

    return {read, busy, busiest, instrumentsUsed, sampleFor, samplePcm, sampleRate, samplePeriod, guess, toSong, reportLines,
            ImportError, DRUMS};
})();

if (typeof module !== "undefined") module.exports = Importer;
