// Techno:bit tracker: the player's sound.
//
// A JavaScript copy of single/player/main.py: the same loops, the same mixing, the same ticks and effects, at
// the board's 7,812.5 samples a second, so the page sounds like the micro:bit. Checked against the player run
// on the PC, sample for sample (only the noise differs: its random numbers come from a different generator).
//
//   Player.render(song, options) -> {samples, rows, sounds}
//     samples: a Uint8Array, 128 = silence, as the speaker gets them
//     rows: [{at, position, row}]: the sample where each row starts (for the cursor)
//     sounds: how many bytes of sound the board would draw for this song (for the memory meter)
//     for the pretend OLED screen, 4 a frame (one for each voice), what main.py shares with oled.py:
//     heights: each voice's bar, 0-48, as oled.py works it out from voice_note and voice_level (0: no note)
//     notes:   each voice's note code (voice_note; 0: none)
//     louds:   how loud each voice is, out of 4096 (voice_level is this / 4096, exactly)
//     voiceSounds: the sound each voice is playing (voice_sound): its samples ([0] of a sound)
//     insts:   the instrument each voice started its note with (voice_inst, for the LED strip; 0: none yet)
//   options: {position, row}: start here (the voices' instruments are picked up from before it);
//            {loops}: stop after going round the song this many times (1 if not given)
//            {mute}: [true/false for each track]: a muted track is silent (the page's mute buttons)

"use strict";

const Player = (function () {
    const RATE = 7812.5, FRAME = 32, VOICES = 4, LONGEST = 400, GOOD_ENOUGH = 0.001, LOUDEST = 31;
    const NOTHING = 0, STOP = 97;
    const SQUARE = 0, TRIANGLE = 1, SAW = 2, NOISE = 3, DRAWN = 4;
    const NOISE_LENGTH = 1024;
    const TICK_OWES = 78125;
    const MOST_SAMPLES = Math.round(RATE * 60 * 20);  // never render more than 20 minutes

    function frequency(code) {
        return 440 * Math.pow(2, (code + 11 - 69) / 12);
    }

    function findLoop(freq) {
        const period = RATE / freq;
        let best = [0, 0], bestOff = 1.0;
        for (let length = FRAME; length <= LONGEST; length++) {
            const cycles = Math.trunc(length / period + 0.5);
            if (cycles < 1) continue;
            const off = Math.abs(length / period - cycles) / cycles;
            if (off < bestOff) {
                best = [length, cycles];
                bestOff = off;
                if (off < GOOD_ENOUGH) break;
            }
        }
        return best;
    }

    function drawWave(wave, shape, freq) {
        const [length, cycles] = findLoop(freq);
        const samples = new Uint8Array(length + FRAME);
        for (let i = 0; i < length + FRAME; i++) {
            const q = (i * cycles) % length;
            let value;
            if (wave === SQUARE) {
                samples[i] = q * 100 < length * shape ? 128 + LOUDEST : 128 - LOUDEST;
                continue;
            }
            if (wave === TRIANGLE) {
                const up = 4 * q / length;
                value = up < 2 ? up - 1 : 3 - up;
            } else if (wave === SAW) {
                value = 2 * q / length - 1;
            } else {
                value = (shape[Math.floor(q * shape.length / length)] - 7.5) / 7.5;
            }
            samples[i] = Math.trunc(128.5 + LOUDEST * value);
        }
        return [samples, length];
    }

    function makeRandom(seed) {
        // mulberry32: a small random number generator, so the noise comes out the same every time
        let a = seed >>> 0;
        return function () {
            a = (a + 0x6D2B79F5) >>> 0;
            let t = a;
            t = Math.imul(t ^ (t >>> 15), t | 1);
            t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
            return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
        };
    }

    function drawNoise(hold, random) {
        const samples = new Uint8Array(NOISE_LENGTH + FRAME);
        let level = 128;
        for (let i = 0; i < NOISE_LENGTH; i++) {
            if (i % hold === 0) level = 128 + Math.floor(random() * (2 * LOUDEST + 1)) - LOUDEST;
            samples[i] = level;
        }
        for (let i = 0; i < FRAME; i++) samples[NOISE_LENGTH + i] = samples[i];
        return [samples, NOISE_LENGTH];
    }

    function noiseHold(code) {
        if (code >= 49) return 1;
        return Math.trunc(Math.pow(2, (49 - code) / 12) + 0.5);
    }

    const SILENCE = [new Uint8Array(FRAME * 2).fill(128), FRAME];

    function soundKey(number, code, duty) {
        return (number * 128 + code) * 128 + duty;
    }

    function envelopeAt(env, t) {
        const values = env[0], n = values.length;
        if (t < n) return values[t];
        if (env[1] < 0) return values[n - 1];
        return values[env[1] + (t - n) % (n - env[1])];
    }

    // The song as the player holds it: instruments as [wave, shape, volume, pitch, duty] (envelopes
    // [numbers, loop or -1]), patterns as [rows, notes, insts, volumes, effects, amounts].
    function prepare(song) {
        const instruments = {};
        for (const num of Object.keys(song.instruments)) {
            const inst = song.instruments[num];
            const wave = inst.wave[0];
            const shape = wave === SQUARE ? inst.wave[1] : wave === DRAWN ? inst.wave.slice(1) : 0;
            const env = e => (e ? [e[0], e[1] === null ? -1 : e[1]] : null);
            instruments[num] = [wave, shape, env(inst.volume), env(inst.pitch), env(inst.duty)];
        }
        const patterns = {};
        for (const num of Object.keys(song.patterns)) {
            const rows = song.patterns[num];
            const cells = rows.length * VOICES;
            const p = [rows.length, new Uint8Array(cells), new Uint8Array(cells), new Uint8Array(cells).fill(255),
                       new Uint8Array(cells), new Uint8Array(cells)];
            for (let r = 0; r < rows.length; r++) {
                for (let v = 0; v < VOICES; v++) {
                    const cell = rows[r][v], i = r * VOICES + v;
                    if (!cell) continue;
                    p[1][i] = cell[0];
                    p[2][i] = cell[1];
                    if (cell[2] !== null) p[3][i] = cell[2];
                    if (cell[3]) {
                        p[4][i] = "0123456789ABCDEF".indexOf(cell[3][0]) + 1;
                        p[5][i] = parseInt(cell[3].slice(1), 16);
                    }
                }
            }
            patterns[num] = p;
        }
        return {instruments, patterns};
    }

    function drawSounds(song, instruments, patterns) {
        // As draw_sounds in main.py: walk the order list to see which instrument plays which note (and which
        // arpeggio steps), then draw every pitch step and duty of each, once.
        const played = new Map();
        const current = [0, 0, 0, 0], last = [0, 0, 0, 0];
        for (const p of song.order) {
            const pattern = patterns[p];
            for (let i = 0; i < pattern[0] * VOICES; i++) {
                const v = i % VOICES;
                if (pattern[2][i]) current[v] = pattern[2][i];
                const code = pattern[1][i];
                if (code === STOP) last[v] = 0;
                else if (code !== NOTHING) last[v] = code;
                if (current[v] && last[v]) {
                    const key = current[v] * 128 + last[v];
                    if (!played.has(key)) played.set(key, [0]);
                    if (pattern[4][i] === 1) {
                        for (const up of [pattern[5][i] >> 4, pattern[5][i] & 15]) {
                            if (!played.get(key).includes(up)) played.get(key).push(up);
                        }
                    }
                }
            }
        }
        const random = makeRandom(1);
        const noises = {};
        const sounds = new Map();
        let bytes = 0;
        for (const key of [...played.keys()].sort((a, b) => a - b)) {
            const number = Math.floor(key / 128);
            if (!instruments[number]) continue;
            const [wave, shape, , pitch, duty] = instruments[number];
            const steps = pitch ? pitch[0] : [0];
            let duties = [0];
            if (wave === SQUARE) duties = duty ? duty[0] : [shape];
            for (const up of played.get(key)) {
                for (const step of steps) {
                    const code = key % 128 + up + step;
                    if (code < 1 || code > 96) continue;
                    for (const d of duties) {
                        const k = soundKey(number, code, d);
                        if (sounds.has(k)) continue;
                        if (wave === NOISE) {
                            const hold = noiseHold(code);
                            if (!noises[hold]) {
                                noises[hold] = drawNoise(hold, random);
                                bytes += NOISE_LENGTH + FRAME;
                            }
                            sounds.set(k, noises[hold]);
                        } else {
                            const sound = drawWave(wave, wave === SQUARE ? d : shape, frequency(code));
                            bytes += sound[0].length;
                            sounds.set(k, sound);
                        }
                    }
                }
            }
        }
        return {sounds, bytes};
    }

    function render(song, options) {
        options = options || {};
        const {instruments, patterns} = prepare(song);
        const drawn = drawSounds(song, instruments, patterns);
        const sounds = drawn.sounds;
        const loopsWanted = options.loops || 1;
        const mute = options.mute || [false, false, false, false];
        const out = new Uint8Array(MOST_SAMPLES);
        const rowsAt = [];
        let frames = 0;
        const heights = [], notes = [], louds = [], soundsPlayed = [], insts = [];

        let framePays = song.bpm * 128;
        let speed = song.speed;
        const order = song.order;
        let owed = 0, clock = 0;
        const playing = [SILENCE, SILENCE, SILENCE, SILENCE];
        const at = [0, 0, 0, 0];
        const instrument = [0, 0, 0, 0];
        const volume = [64, 64, 64, 64];
        const scale = [1, 1, 1, 1];
        const slide = [0, 0, 0, 0];
        const note = [0, 0, 0, 0];
        const sounding = [0, 0, 0, 0];
        const age = [0, 0, 0, 0];
        let position = options.position || 0;
        let loops = 0;
        let r = options.row || 0;
        const mix = new Int32Array(FRAME);

        // Starting part-way: each voice's instrument is the last one it had before here.
        if (position > 0 || r > 0) {
            for (let k = 0; k <= position && k < order.length; k++) {
                const pattern = patterns[order[k]];
                const end = k === position ? Math.min(r, pattern[0]) : pattern[0];
                for (let i = 0; i < end * VOICES; i++) {
                    if (pattern[2][i]) instrument[i % VOICES] = pattern[2][i];
                }
            }
        }

        while (true) {
            const pattern = patterns[order[position]];
            if (r >= pattern[0]) r = 0;
            let jump = -1, breakRow = -1;
            while (r < pattern[0]) {
                rowsAt.push({at: clock, position: position, row: r});
                let tick = 0;
                while (tick < speed) {
                    for (let v = 0; v < VOICES; v++) {
                        const i = r * VOICES + v;
                        const effect = pattern[4][i], amount = pattern[5][i];
                        let starts = 0;
                        if (effect === 15 && amount >> 4 === 13) starts = amount & 15;
                        if (tick === starts) {
                            if (pattern[2][i]) instrument[v] = pattern[2][i];
                            const code = pattern[1][i];
                            if (code === STOP) {
                                playing[v] = SILENCE;
                                at[v] = 0;
                                note[v] = 0;
                            } else if (code !== NOTHING && instrument[v]) {
                                note[v] = code;
                                sounding[v] = instrument[v];
                                age[v] = 0;
                                volume[v] = 64;
                            }
                            if (pattern[3][i] !== 255) volume[v] = pattern[3][i];
                            if (effect === 13) volume[v] = Math.min(amount, 64);
                        }
                        if (tick === 0) {
                            if (effect === 12) jump = amount;
                            else if (effect === 14) breakRow = (amount >> 4) * 10 + (amount & 15);
                            else if (effect === 16 && amount > 0) {
                                if (amount < 32) speed = amount;
                                else framePays = amount * 128;
                            }
                        }
                        if (effect === 11) {
                            if (amount) slide[v] = amount;
                            if (tick > 0) {
                                if (slide[v] >> 4) volume[v] = Math.min(volume[v] + (slide[v] >> 4), 64);
                                else volume[v] = Math.max(volume[v] - (slide[v] & 15), 0);
                            }
                        }
                        if (effect === 15 && amount >> 4 === 12 && tick === (amount & 15)) volume[v] = 0;
                        if (note[v] && instruments[sounding[v]]) {
                            const [wave, shape, volEnv, pitchEnv, dutyEnv] = instruments[sounding[v]];
                            if (age[v] === 0 || tick === 0 || pitchEnv || dutyEnv || effect === 1) {
                                let code = note[v];
                                if (pitchEnv) code = code + envelopeAt(pitchEnv, age[v]);
                                if (effect === 1) {
                                    if (tick % 3 === 1) code = code + (amount >> 4);
                                    else if (tick % 3 === 2) code = code + (amount & 15);
                                }
                                let duty = 0;
                                if (wave === SQUARE) duty = dutyEnv ? envelopeAt(dutyEnv, age[v]) : shape;
                                const sound = sounds.get(soundKey(sounding[v], code, duty)) || SILENCE;
                                if (playing[v] !== sound) {
                                    playing[v] = sound;
                                    at[v] = clock % sound[1];
                                }
                            }
                            let loud = volume[v] * 64;
                            if (volEnv) loud = volume[v] * envelopeAt(volEnv, age[v]);
                            scale[v] = loud / 4096;
                            age[v] = age[v] + 1;
                        } else {
                            scale[v] = volume[v] / 64;
                        }
                    }
                    owed = owed + TICK_OWES;
                    let n = Math.floor(owed / framePays);
                    owed = owed - n * framePays;
                    tick = tick + 1;
                    while (n > 0) {
                        // Mix as the board does: voice 0 copied in, voices 1-3 added; a voice below full volume
                        // turned down first. Each step is cut to 0-255, as an AudioFrame is.
                        for (let v = 0; v < VOICES; v++) {
                            const sound = playing[v];
                            const a = at[v], s = sound[0];
                            for (let j = 0; j < FRAME; j++) {
                                let d = mute[v] ? 128 : s[a + j];
                                if (scale[v] < 1) d = Math.max(0, Math.min(255, Math.trunc(128 + (d - 128) * scale[v])));
                                mix[j] = v === 0 ? d : Math.max(0, Math.min(255, mix[j] + d - 128));
                            }
                            let next = a + FRAME;
                            if (next >= sound[1]) next = next - sound[1];
                            at[v] = next;
                        }
                        if (clock + FRAME > MOST_SAMPLES) {
                            return finish();
                        }
                        out.set(mix, clock);
                        for (let v = 0; v < VOICES; v++) {
                            heights.push(note[v] ? Math.min(48, Math.trunc(scale[v] * 48)) : 0);
                            notes.push(note[v]);
                            louds.push(Math.round(scale[v] * 4096));
                            soundsPlayed.push(playing[v][0]);
                            insts.push(sounding[v]);
                        }
                        clock = clock + FRAME;
                        frames++;
                        n = n - 1;
                    }
                }
                if (jump >= 0 || breakRow >= 0) break;
                r = r + 1;
            }
            r = 0;
            if (breakRow >= 0) r = breakRow;
            if (jump >= 0) {
                if (jump <= position) loops = loops + 1;
                position = jump;
            } else {
                position = position + 1;
            }
            if (position >= order.length) {
                position = song.restart;
                loops = loops + 1;
            }
            if (loops >= loopsWanted || position >= order.length) return finish();
        }

        function finish() {
            return {samples: out.slice(0, clock), rows: rowsAt, sounds: drawn.bytes, rate: RATE,
                    heights: Uint8Array.from(heights), notes: Uint8Array.from(notes),
                    louds: Uint16Array.from(louds), voiceSounds: soundsPlayed, insts: Uint8Array.from(insts)};
        }
    }

    // How many bytes of sound the board draws for this song (for the page's memory meter).
    function soundBytes(song) {
        const {instruments, patterns} = prepare(song);
        return drawSounds(song, instruments, patterns).bytes;
    }

    return {render, soundBytes, RATE};
})();

if (typeof module !== "undefined") module.exports = Player;
