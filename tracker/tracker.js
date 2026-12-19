// Techno:bit tracker: the page. The grid, the keys, the order list, the instruments, playing and saving.
//
// The song lives in one object (the format is in song.js). Every change goes through change(), which keeps a
// copy for Undo, redraws the page and saves the song in the browser (so it's still there next time).

"use strict";

const $ = id => document.getElementById(id);
const RATE = Player.RATE;
const STORE = "technobit-tracker";
const FILE_SPACE = 20 * 1024, CHUNK = 128, CHUNK_DATA = 126;  // the micro:bit's files, as make_editor_copy.py counts them
// The board's memory for a song (measured 13 Dec, with the patterns kept packed): its sounds, song.bin, and about
// 7 KB more that Python needs for them, and the OLED screen if it's on. 37.4 KB has played right through (Carol of
// the Bells with every screen effect, 13 Dec); 41.1 KB started with 10 KB still free (Canon, every effect).
const FITS = 38 * 1024, MIGHT_FIT = 44 * 1024, OVERHEAD = 7 * 1024;
// The OLED screen's memory on the board, for each choice: oled.py loaded and the screen started (measured 13 Dec
// with Canon, 26.6 KB free with no screen; the tracker view's part grows a little with the song).
const OLED_MEMORY = {"tracker": 11.6, "tracker+flash": 12.2, "bars": 7.5, "bars+flash": 9.1, "notes": 4.8,
                     "notes+flash": 6.0, "waves": 4.9, "waves+flash": 6.1, "scope": 5.2, "scope+flash": 6.3};
const OLED_STORE = "technobit-oled";
// The LED strip's memory on the board, for each effect: strip.py loaded and started (measured 17 Dec 2026 with
// 10 lights; the rainbow is a guess: it was never measured alone).
const STRIP_MEMORY = {"meter": 1.8, "rainbow": 2.5, "tracks": 3.2};
const STRIP_STORE = "technobit-strip";
const two = Song.two;

let song;
// The cursor (position in the order list, row, track, field), the keyboard's octave and step, the instrument new
// notes use, and the selected block (sel: from row r0, track v0 to row r1, track v1; null when nothing is selected).
const view = {pos: 0, row: 0, track: 0, field: 0, octave: 4, step: 1, inst: 1, typed: 0, sel: null};
const mute = [false, false, false, false];
const solo = [false, false, false, false];
let undoStack = [], redoStack = [];
let clipboard = null;

// --- The song ---

function clone(x) {
    return JSON.parse(JSON.stringify(x));
}

function emptyPattern(rows) {
    return Array.from({length: rows}, () => [null, null, null, null]);
}

function newSong() {
    const drums = setInstruments(SETS[0]), melody = setInstruments(SETS[2]), bass = setInstruments(SETS[3]);
    const s = {title: "", by: "", message: [], bpm: 150, speed: 6, restart: 0, order: [0], instruments: {},
               patterns: {0: emptyPattern(64)}};
    [melody[0], bass[0], drums[0], drums[2], drums[4]].forEach((inst, i) => { s.instruments[i + 1] = clone(inst); });
    return s;
}

function patNum() { return song.order[view.pos]; }
function pattern() { return song.patterns[patNum()]; }
function instNumbers() { return Object.keys(song.instruments).map(Number).sort((a, b) => a - b); }
function patNumbers() { return Object.keys(song.patterns).map(Number).sort((a, b) => a - b); }

// A pattern number not used yet (after the last, if there's room), or null when all 256 are used.
function newNumber() {
    const used = patNumbers();
    for (let n = used[used.length - 1] + 1; n <= 255; n++) if (!song.patterns[n]) return n;
    for (let n = 0; n <= 255; n++) if (!song.patterns[n]) return n;
    return null;
}

// Put a new pattern (its rows) after the one we're on, in the order list, and go to it.
function insertPattern(rows) {
    const n = newNumber();
    if (n === null) return status("A song can have patterns 00 to 255: they're all used.", true);
    change(() => { song.patterns[n] = rows; song.order.splice(view.pos + 1, 0, n); view.pos++; view.row = 0; });
}

function clampView() {
    view.pos = Math.max(0, Math.min(view.pos, song.order.length - 1));
    view.row = Math.max(0, Math.min(view.row, pattern().length - 1));
    if (!song.instruments[view.inst]) view.inst = instNumbers()[0] || 1;
}

function change(fn, options) {
    undoStack.push(JSON.stringify(song));
    if (undoStack.length > 300) undoStack.shift();
    redoStack = [];
    fn();
    changed(options);
}

function changed(options) {
    options = options || {};
    clampView();
    renderAll(options);
    scheduleSave();
}

function undo() {
    if (!undoStack.length) return;
    redoStack.push(JSON.stringify(song));
    song = JSON.parse(undoStack.pop());
    changed();
    status("Undone.");
}

function redo() {
    if (!redoStack.length) return;
    undoStack.push(JSON.stringify(song));
    song = JSON.parse(redoStack.pop());
    changed();
    status("Redone.");
}

let saveTimer = null;
function scheduleSave() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
        if (window.tourBusy) return;   // the "Show me" guide is running: keep your song, not its song
        try {
            localStorage.setItem(STORE, JSON.stringify({song, octave: view.octave, step: view.step}));
        } catch (e) { /* the browser won't keep it: the song still saves to a file */ }
    }, 400);
    clearTimeout(meterTimer);
    meterTimer = setTimeout(renderMeter, 300);
}

// Has anything been written in the song's patterns?
function hasCells(s) {
    return Object.values(s.patterns).some(p => p.some(row => row.some(cell => !Song.isEmptyCell(cell))));
}

function load() {
    try {
        const saved = JSON.parse(localStorage.getItem(STORE));
        // A kept song comes back, unless nothing was ever written in it.
        if (saved && saved.song && saved.song.order && saved.song.patterns && hasCells(saved.song)) {
            song = saved.song;
            view.octave = saved.octave || 4;
            view.step = saved.step === undefined ? 1 : saved.step;
            return;
        }
    } catch (e) { /* nothing saved, or something unreadable: start with the first example */ }
    // The first visit: Korobeiniki, ready to play, or in the Beat maker a song made with it (New starts an empty song).
    const firstFile = firstMode() === "beats" ? "first_beats.py" : "korobeiniki.py";
    const first = EXAMPLES.find(ex => ex.file === firstFile) || EXAMPLES[0];
    song = first ? Song.readText(first.text, first.file) : newSong();
}

// Is the song good? The same checks as compile_song.py: write it as text and read it back.
function check() {
    try {
        const s = Song.readText(Song.writeText(song));
        return {song: s, bin: Song.pack(s)};
    } catch (e) {
        return {error: e.message.replace(/^song\.py, line \d+: /, "").replace(/^song\.py: /, "")};
    }
}

// --- Drawing the page ---

function renderAll(options) {
    options = options || {};
    $("title").value = song.title;
    $("by").value = song.by;
    $("bpm").value = song.bpm;
    $("speed").value = song.speed;
    $("rows").value = pattern().length;
    $("restart").value = song.restart;
    renderOrder();
    renderTracks();
    renderGrid();
    renderInstruments();
    if (options.editor !== false) renderEditor();
    renderBeats();
}

function renderOrder() {
    const ol = $("order");
    ol.innerHTML = "";
    song.order.forEach((p, pos) => {
        const li = document.createElement("li");
        li.textContent = two(pos) + ": pattern " + two(p);
        li.title = "Position " + pos + " plays pattern " + two(p) + " (" + song.patterns[p].length + " rows)";
        if (pos === view.pos) li.className = "on";
        li.onclick = () => { view.pos = pos; clampView(); renderAll({editor: false}); $("grid").focus(); };
        ol.appendChild(li);
    });
    const on = ol.querySelector(".on");
    if (on) on.scrollIntoView({block: "nearest"});
    showWhere();
}

// The line above the pattern on a phone (where the side panels don't show): the song, and where we are in it.
function showWhere() {
    const playing = play ? (play.mode === "pattern" ? "▶ looping pattern · " : "▶ playing · ") : "";
    $("where").textContent = playing + (song.title || "My song") + " · order " + two(view.pos) + " · pattern " +
        two(song.order[view.pos]);
}

// Which tracks are silent: with any track on solo, only the solo tracks play; otherwise the muted ones are silent.
function silentTracks() {
    const anySolo = solo.some(Boolean);
    return [0, 1, 2, 3].map(v => anySolo ? !solo[v] : mute[v]);
}

function renderTracks() {
    const div = $("tracks");
    div.innerHTML = "";
    const silent = silentTracks();
    for (let v = 0; v < 4; v++) {
        const t = document.createElement("div");
        const name = document.createElement("span");
        name.innerHTML = '<span class="word">Track </span>' + (v + 1);   // just the number on a phone
        name.title = "Track " + (v + 1) + ": plays one sound at a time. The 4 tracks play together";
        if (silent[v]) name.className = "silent";
        const m = document.createElement("button");
        m.textContent = "M";
        m.className = mute[v] ? "muted" : "";
        m.title = "Mute: silence this track. Click again to hear it";
        m.onclick = () => { mute[v] = !mute[v]; renderTracks(); markLanes(); remix(); };
        const s = document.createElement("button");
        s.textContent = "S";
        s.className = solo[v] ? "solo" : "";
        s.title = "Solo: hear only this track (and any other on solo). Click again to hear them all";
        s.onclick = () => { solo[v] = !solo[v]; renderTracks(); markLanes(); remix(); };
        const buttons = document.createElement("span");
        buttons.append(m, s);
        t.append(name, buttons);
        div.appendChild(t);
    }
}

function fieldTexts(cell) {
    const c = cell || [0, 0, null, null];
    return [Song.noteName(c[0]), c[1] ? two(c[1]) : "..", c[2] === null ? "..." : "v" + two(c[2]), c[3] || "..."];
}

function renderGrid() {
    const p = pattern();
    const html = [];
    for (let r = 0; r < p.length; r++) {
        const cls = "r" + (r % 16 === 0 ? " bar" : r % 4 === 0 ? " beat" : "");
        html.push('<div class="' + cls + '"><span class="n">' + (r < 10 ? "0" : "") + r + "</span>");
        for (let v = 0; v < 4; v++) {
            const cell = p[r][v];
            const texts = fieldTexts(cell);
            html.push('<span class="c">');
            texts.forEach((t, f) => {
                let cls = "f" + f;
                if (t[0] === ".") cls += " empty";
                if (f === 1 && cell && cell[1] && !song.instruments[cell[1]]) cls += " bad";
                html.push('<span class="' + cls + '" data-r="' + r + '" data-v="' + v + '" data-f="' + f + '">' + t + "</span>");
                if (f < 3) html.push('<span class="sp' + (f + 1) + '"> </span>');   // a space (hidden with its field in short cells)
            });
            html.push("</span>");
        }
        html.push("</div>");
    }
    $("grid").innerHTML = html.join("");
    if (play && play.lastRow >= 0) markPlaying(play.rows[play.lastRow]);
    markSel();
    markCursor();
}

// The selected block as rows top..bottom and tracks left..right, or null. A selection belongs to one pattern.
function selBox() {
    const s = view.sel;
    if (!s || s.pos !== view.pos) return null;
    const last = pattern().length - 1;
    return {top: Math.min(s.r0, s.r1, last), bottom: Math.min(Math.max(s.r0, s.r1), last),
            left: Math.min(s.v0, s.v1), right: Math.max(s.v0, s.v1)};
}

function describeBox(b) {
    return "rows " + b.top + "-" + b.bottom + ", " +
        (b.left === b.right ? "track " + (b.left + 1) : "tracks " + (b.left + 1) + "-" + (b.right + 1));
}

function markSel() {
    const grid = $("grid");
    grid.querySelectorAll(".c.sel").forEach(c => c.classList.remove("sel"));
    const b = selBox();
    if (!b) return;
    for (let r = b.top; r <= b.bottom; r++) {
        const cells = grid.children[r].querySelectorAll(".c");
        for (let v = b.left; v <= b.right; v++) cells[v].classList.add("sel");
    }
}

// Stretch the selection from where it started (or from the cursor) to row r, track v; the cursor goes there.
function select(r, v) {
    if (!selBox()) view.sel = {pos: view.pos, r0: view.row, v0: view.track};
    view.sel.r1 = r;
    view.sel.v1 = v;
    view.row = r;
    view.track = v;
    view.typed = 0;
    markSel();
    markCursor();
}

function markCursor() {
    const grid = $("grid");
    const old = grid.querySelector(".cur");
    if (old) old.classList.remove("cur");
    const row = grid.children[view.row];
    if (!row) return;
    const span = row.querySelectorAll(".c")[view.track].querySelector('[data-f="' + view.field + '"]');
    span.classList.add("cur");
    renderPad();
    // Keep the cursor's row in view, with a few rows around it.
    const top = row.offsetTop - grid.offsetTop, h = row.offsetHeight;
    if (top - 3 * h < grid.scrollTop) grid.scrollTop = Math.max(0, top - 3 * h);
    else if (top + 4 * h > grid.scrollTop + grid.clientHeight) grid.scrollTop = top + 4 * h - grid.clientHeight;
    describeCursor();
}

function renderInstruments() {
    renderPad();   // the pad shows the instrument picked
    const ul = $("instruments");
    ul.innerHTML = "";
    for (const n of instNumbers()) {
        const li = document.createElement("li");
        const name = document.createElement("span");
        name.textContent = two(n) + " " + song.instruments[n].name;
        const code = usualNote(n);
        const t = document.createElement("button");
        t.textContent = "▶";
        t.title = "Hear it (" + Song.noteName(code) + ", the note the song plays it on most)";
        t.onclick = e => { e.stopPropagation(); previewInstrument(song.instruments[n], code); };
        li.append(name, t);
        if (n === view.inst) li.className = "on";
        li.title = "Click to pick it: new notes use it, and the editor below changes it";
        li.onclick = () => { view.inst = n; renderInstruments(); renderEditor(); };
        ul.appendChild(li);
    }
    const on = ul.querySelector(".on");
    if (on) on.scrollIntoView({block: "nearest"});
}

// The note an instrument is played on most in the song (C-4 if no note uses it yet): what its ▶ plays,
// so a drum sounds like a drum and a bass like a bass.
function usualNote(n) {
    const count = {};
    for (const p of Object.values(song.patterns))
        for (const row of p)
            for (const c of row)
                if (c && c[1] === n && c[0] >= 1 && c[0] <= 96) count[c[0]] = (count[c[0]] || 0) + 1;
    let best = Song.noteCode("C-4"), most = 0;
    for (const code in count) if (count[code] > most) { most = count[code]; best = Number(code); }
    return best;
}

function renderEditor() {
    const inst = song.instruments[view.inst];
    $("editor").hidden = !inst;
    if (!inst) return;
    $("instnum").textContent = "Instrument " + two(view.inst);
    $("instname").value = inst.name;
    const wave = inst.wave[0];
    $("wave").value = wave;
    $("dutyrow").hidden = wave !== 0;
    $("envdutyrow").hidden = wave !== 0;
    $("cvduty").hidden = wave !== 0;
    $("dutyval").value = wave === 0 ? inst.wave[1] : 50;
    $("drawnrow").hidden = wave !== Song.DRAWN;
    if (wave === Song.DRAWN) {
        $("points").value = inst.wave.length - 1;
        drawWaveCanvas();
    }
    for (const [name] of Song.ENVELOPES) {
        const input = $("env" + name);
        input.value = inst[name] ? Song.envelopeText(inst[name]) : "";
        input.classList.remove("wrong");
        drawEnvelope(name, inst[name]);
    }
    renderTryKeys();
}

function drawWaveCanvas() {
    const cv = $("drawn"), g = cv.getContext("2d");
    const points = song.instruments[view.inst].wave.slice(1);
    g.clearRect(0, 0, cv.width, cv.height);
    const w = cv.width / points.length, h = cv.height / 16;
    g.fillStyle = "#7fc8ff";
    points.forEach((p, i) => g.fillRect(i * w + 1, cv.height - (p + 1) * h, w - 2, h));
    g.fillStyle = "#2c303b";
    g.fillRect(0, cv.height / 2, cv.width, 1);
}

function drawEnvelope(name, env) {
    const cv = $("cv" + name), g = cv.getContext("2d");
    g.clearRect(0, 0, cv.width, cv.height);
    const [, low, high] = Song.ENVELOPES.find(e => e[0] === name);
    if (!env) {
        g.fillStyle = "#6c7282";
        g.font = "12px system-ui";
        g.fillText("none", 6, 24);
        return;
    }
    const [values, loop] = env;
    const n = Math.max(values.length, 16), w = cv.width / n;
    const y = v => cv.height - 2 - (v - Math.min(low, 0)) / (high - Math.min(low, 0)) * (cv.height - 4);
    const zero = y(Math.max(low, 0));
    values.forEach((v, i) => {
        g.fillStyle = loop !== null && i >= loop ? "#ffb86b" : "#8be08b";
        const top = Math.min(y(v), zero);
        g.fillRect(i * w + 1, top, Math.max(1, w - 2), Math.max(1, Math.abs(zero - y(v))));
    });
}

function renderTryKeys() {
    const div = $("trykeys");
    div.innerHTML = "";
    for (let k = 0; k <= 12; k++) {
        const code = view.octave * 12 + k + 1;
        if (code > 96) break;
        const b = document.createElement("button");
        b.textContent = Song.noteName(code);
        if (Song.noteName(code)[1] === "#") b.className = "black";
        b.onclick = () => previewInstrument(song.instruments[view.inst], code);
        div.appendChild(b);
    }
}

function renderSets() {
    const set = SETS[$("sets").value];
    $("setabout").textContent = set.about;
    const ul = $("setlist");
    ul.innerHTML = "";
    for (const inst of setInstruments(set)) {
        const li = document.createElement("li");
        const name = document.createElement("span");
        name.textContent = inst.name;
        const t = document.createElement("button");
        t.textContent = "▶";
        t.title = "Hear it (" + Song.noteName(set.tryAt) + ")";
        t.onclick = () => previewInstrument(inst, set.tryAt);
        const a = document.createElement("button");
        a.textContent = "+ add";
        a.title = "Add it to the song's instruments";
        a.onclick = () => addInstruments([inst]);
        li.append(name, t, a);
        ul.appendChild(li);
    }
}

function addInstruments(list) {
    const free = [];
    for (let n = 1; n <= 99 && free.length < list.length; n++) if (!song.instruments[n]) free.push(n);
    if (free.length < list.length) {
        status("A song can have instruments 01 to 99: there isn't room for " + list.length + " more.", true);
        return;
    }
    change(() => {
        list.forEach((inst, i) => { song.instruments[free[i]] = clone(inst); });
        view.inst = free[0];
    });
    status("Added " + list.map((inst, i) => two(free[i]) + " " + inst.name).join(", ") + ".");
}

let meterTimer = null;
function renderMeter() {
    const result = check();
    const m = $("meter");
    if (result.error) {
        m.innerHTML = '<span class="bad">Won\'t compile: ' + escapeHtml(result.error) + "</span>";
        return;
    }
    const chunks = (name, size) => 1 + Math.max(0, Math.ceil((size - (CHUNK - (3 + name.length) - 1)) / CHUNK_DATA));
    const playerSize = new TextEncoder().encode(BOARD_PLAYER).length;
    const screenFile = oledFile(), lightsFile = stripFile();
    const files = (chunks("main.py", playerSize) + chunks("song.bin", result.bin.length) +
                   (screenFile ? chunks("oled.py", new TextEncoder().encode(screenFile).length) : 0) +
                   (lightsFile ? chunks("strip.py", new TextEncoder().encode(lightsFile).length) : 0)) * CHUNK;
    const filesPct = Math.round(files * 100 / FILE_SPACE);
    const memory = Player.soundBytes(result.song) + result.bin.length + OVERHEAD +
                   (screenFile ? Math.round(OLED_MEMORY[oledKey()] * 1024) : 0) +
                   (lightsFile ? Math.round(STRIP_MEMORY[strip.fx] * 1024) : 0);
    const kb = n => (n / 1024).toFixed(1) + " KB";
    const filesCls = files <= FILE_SPACE ? "ok" : "bad";
    const memCls = memory <= FITS ? "ok" : memory <= MIGHT_FIT ? "warn" : "bad";
    const memText = memory <= FITS ? "fits" : memory <= MIGHT_FIT ? "might not fit: try it on a board" : "too big";
    m.innerHTML = 'song.bin ' + result.bin.length.toLocaleString() + ' bytes · <span class="' + filesCls +
        '" title="The player, song.bin and the extras (the OLED screen\'s oled.py or the LED strip\'s strip.py, if one is on) together, of the micro:bit\'s 20 KB of files">files ' + filesPct + '%</span> · ' +
        '<span class="' + memCls + '" title="Memory the board needs for the song: its sounds, its patterns, the OLED screen or LED strip (if one is on) and the rest. Up to 38 KB has played on a board; past 44 KB is likely too much">memory ' +
        kb(memory) + ": " + memText + "</span>";
    if (!play) {
        drawOledStill();
        drawStripStill();
    }
}

// What a number box means: its number, kept from low to high (0 too: 0 in a box from 1 means 1). Empty, or not a
// number at all: the usual one.
function numberIn(text, low, high, usual) {
    const n = Math.round(Number(text));
    if (String(text).trim() === "" || !Number.isFinite(n)) return usual;
    return Math.max(low, Math.min(high, n));
}

function escapeHtml(s) {
    return s.replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
}

// --- The status line: what's under the cursor ---

let statusTimer = null;
function status(text, error) {
    const s = $("status");
    s.textContent = text;
    s.className = error ? "error" : "";
    clearTimeout(statusTimer);
    statusTimer = setTimeout(describeCursor, error ? 8000 : 3000);
}

const EFFECTS = [
    ["0xy", "Arpeggio", "tick by tick: the note, x semitones up, y up, round and round (a chiptune chord). 047 is a major chord"],
    ["Axy", "Volume slide", "x up or y down on every tick after the row's first. A00 repeats the last slide"],
    ["Bxx", "Jump", "after this row, go to position xx of the order list"],
    ["Cxx", "Volume", "set the volume. The amount is hex: C40 = 64, full; C20 = half"],
    ["Dxx", "Pattern break", "end this pattern after this row; start the next at row xx (D10 = row 10)"],
    ["ECx", "Cut", "silence the note after x ticks"],
    ["EDx", "Delay", "start the note x ticks late"],
    ["Fxx", "Speed or bpm", "under 20 (hex): the speed (ticks a row); 20 and over: the bpm (F96 = 150)"],
    ["1xx 2xx 3xx", "Pitch slides", "not played yet: the board ignores them for now"],
];

// --- Little songs for Help's "hear it" buttons ---
// Each is a list of rows, a row a list of cells (track 1, 2...). A cell: [note, instrument, volume, effect].
// Instruments: 1 lead, 2 piano, 3 kick, 4 hat, 5 bass, all from the sets.
const cellOf = (note, inst, vol, fx) => [Song.noteCode(note), inst || 0, vol === undefined ? null : vol, fx || null];
const fxOnly = fx => [0, 0, null, fx];
const SCALE = ["C-4", "D-4", "E-4", "F-4", "G-4", "A-4", "B-4", "C-5"];
const rowsOf = (n, fn) => Array.from({length: n}, (_, r) => fn(r));
const DEMOS = {
    // Effects (the key is the effect's code in EFFECTS)
    "0xy": () => rowsOf(24, r => [r === 0 ? cellOf("C-4", 1, undefined, "047") : r === 12 ? cellOf("A-3", 1, undefined, "037") :
                                  fxOnly(r < 12 ? "047" : "037")]),
    "Axy": () => rowsOf(32, r => [r === 0 ? cellOf("C-4", 1, 64) : r === 16 ? cellOf("C-4", 1, 0) : fxOnly(r < 16 ? "A01" : "A10")]),
    "Cxx": () => rowsOf(16, r => [r % 4 === 0 ? cellOf("C-4", 1, undefined, ["", "C30", "C18", "C08"][r / 4]) : null]),
    "ECx": () => rowsOf(32, r => [r % 2 === 0 ? cellOf(SCALE[(r / 2) % 8], 1, undefined, r >= 16 ? "EC2" : "") : null]),
    "EDx": () => rowsOf(32, r => [r % 8 === 0 ? cellOf("C-4", 3) : null,
                                  r % 2 === 0 ? cellOf("C-4", 4, undefined, r >= 16 && r % 4 === 2 ? "ED3" : "") : null]),
    "Fxx": () => rowsOf(32, r => [r % 2 === 0 ? cellOf(SCALE[(r / 2) % 8], 1, undefined, r === 16 ? "F03" : "") : null]),
    // Help's other buttons
    scale: () => rowsOf(16, r => [r % 2 === 0 ? cellOf(SCALE[r / 2], 1) : null]),
    four: () => rowsOf(32, r => [
        r % 4 === 0 ? cellOf(["E-4", "G-4", "A-4", "G-4", "E-4", "D-4", "C-4", "D-4"][r / 4], 1) : null,
        r === 0 ? cellOf("C-3", 5) : r === 16 ? cellOf("A-2", 5) : null,
        r % 8 === 0 ? cellOf("C-4", 3) : null,
        r % 2 === 0 ? cellOf("C-4", 4) : null,
    ]),
};

function demoSong(rows) {
    const named = (set, name) => setInstruments(set).find(inst => inst.name === name);
    const p = emptyPattern(rows.length);
    rows.forEach((cells, r) => cells.forEach((c, v) => { if (c) p[r][v] = c; }));
    return {title: "", by: "", message: [], bpm: 150, speed: 6, restart: 0, order: [0], patterns: {0: p},
            instruments: {1: named(SETS[2], "lead"), 2: named(SETS[2], "piano"), 3: named(SETS[0], "kick"),
                          4: named(SETS[0], "hat"), 5: setInstruments(SETS[3])[0]}};
}

function playDemo(name) {
    stopPlayback();
    playLittle(demoSong(DEMOS[name]()));
}

// The effects table (under Keys and effects, and in Help), with a ▶ for each effect there's a demo of.
function fillEffects(table) {
    for (const [code, name, what] of EFFECTS) {
        const tr = table.insertRow();
        tr.insertCell().textContent = code;
        tr.insertCell().textContent = name + ": " + what;
        const td = tr.insertCell();
        if (DEMOS[code]) {
            const b = document.createElement("button");
            b.textContent = "▶";
            b.className = "hear";
            b.title = "Hear it";
            b.onclick = () => playDemo(code);
            td.appendChild(b);
        }
    }
}

function explainEffect(fx) {
    const k = fx[0], xy = parseInt(fx.slice(1), 16), x = xy >> 4, y = xy & 15;
    switch (k) {
        case "0": return "arpeggio: the note, then " + x + " and " + y + " semitones up, round and round";
        case "A": return xy === 0 ? "volume slide: the same as this track's last slide" :
            x ? "volume slide: up " + x + " a tick" : "volume slide: down " + y + " a tick";
        case "B": return "after this row, jump to position " + xy + " of the order list";
        case "C": return "set the volume to " + Math.min(xy, 64) + " of 64";
        case "D": return "end the pattern after this row; the next one starts at row " + (x * 10 + y);
        case "E":
            if (x === 12) return "cut the note after " + y + " ticks";
            if (x === 13) return "start the note " + y + " ticks late";
            return "an E effect the player doesn't play: it's ignored";
        case "F": return xy === 0 ? "F00 does nothing" : xy < 32 ? "speed " + xy + ": " + xy + " ticks a row" : "bpm " + xy;
        case "1": case "2": case "3": return "a pitch slide: not played yet (the board ignores it)";
        default: return "an effect the player doesn't play: it's ignored";
    }
}

// A small screen (a phone, or a tablet held upright): the tabs and the note pad show.
function onPhone() {
    return matchMedia("(max-width: 900px)").matches;
}

// The note pad's labels: the octave, and the instrument a tapped note gets.
function renderPad() {
    $("padoct").textContent = view.octave;
    const inst = song.instruments[view.inst];
    $("padinst").textContent = inst ? two(view.inst) + " " + inst.name : "none";
}

function describeCursor() {
    const s = $("status");
    s.className = "";
    if (beats.mode === "beats") { s.textContent = ""; return; }   // no cursor in the Beat maker
    const b = selBox();
    if (b) {
        s.textContent = "Selected " + describeBox(b) + ": Ctrl+C copy · Ctrl+X cut · Delete clear · " +
            "Ctrl+↑/↓ a semitone up/down, Ctrl+Shift+↑/↓ an octave · Esc unselect";
        return;
    }
    const cell = pattern()[view.row][view.track] || [0, 0, null, null];
    const where = "Pattern " + two(patNum()) + ", row " + view.row + ", track " + (view.track + 1) + ": ";
    let text;
    if (view.field === 0) {
        text = cell[0] === 0 ? (onPhone() ? "note: tap a key on the note pad below, or === to stop the track" :
                                "note: play one with the keyboard (Z S X D C... and Q 2 W 3 E...), 1 for === (stop)") :
            cell[0] === Song.STOP ? "=== stop: this track goes silent" :
            "note " + Song.noteName(cell[0]).replace("-", "") + " (C-4 is middle C)";
    } else if (view.field === 1) {
        text = !cell[1] ? (onPhone() ? "instrument: .. means the track's last one; pick one with Inst − / + on the pad, then tap a note" :
                           "instrument: .. means the track's last one; type two digits to choose") :
            song.instruments[cell[1]] ? "instrument " + two(cell[1]) + ": " + song.instruments[cell[1]].name :
            "instrument " + two(cell[1]) + " isn't in the song: add it, or change this";
    } else if (view.field === 2) {
        text = cell[2] === null ? "volume: ... means no change; type two digits, 00 to 64" : "volume " + cell[2] + " of 64";
    } else {
        text = cell[3] ? cell[3] + ": " + explainEffect(cell[3]) : "effect: type three characters, like A04 (Keys and effects, below)";
    }
    s.textContent = where + text;
}

// --- Playing ---

let audioCtx = null;
let play = null;          // what's playing: {src, start, rows, total, mode, lastRow}
let previewSrc = null;

function ctx() {
    if (!audioCtx) audioCtx = new AudioContext();
    audioCtx.resume();
    return audioCtx;
}

function toBuffer(samples) {
    // The board's samples, each held twice at 15,625 a second (browsers don't all take 7,812.5)
    const c = ctx();
    const buffer = c.createBuffer(1, samples.length * 2, RATE * 2);
    const d = buffer.getChannelData(0);
    for (let i = 0; i < samples.length; i++) {
        const x = (samples[i] - 128) / 128;
        d[2 * i] = x;
        d[2 * i + 1] = x;
    }
    return buffer;
}

function startPlayback(mode) {
    stopPlayback();
    const result = check();
    if (result.error) {
        status("The song won't play: " + result.error, true);
        return;
    }
    let s = result.song;
    const options = {};
    if (mode === "pattern") s = Object.assign({}, s, {order: [patNum()], restart: 0});
    if (mode === "here") {
        options.position = view.pos;
        options.row = view.row;
    }
    play = {song: s, options, mode, lastRow: -1, screen: makeOled(s), rowsSeen: 0, barsAt: 0, fadeAt: 0,
            lights: makeStrip(), lightsAt: 0};
    playFrom(null);
    if (play) requestAnimationFrame(followPlay);
    showWhere();
}

// Make the sound (with the tracks muted or on solo as they are now) and start it. `from(when)` says how many samples
// in to start, given the moment it will start (making the sound takes a moment, so that's worked out after).
function playFrom(from) {
    const out = Player.render(play.song, Object.assign({mute: silentTracks()}, play.options));
    if (!out.samples.length) { play = null; return; }
    const c = ctx();
    const when = c.currentTime + 0.05;
    const offset = from ? from(when, out.samples.length) : 0;
    if (offset === null) return;
    const src = c.createBufferSource();
    src.buffer = toBuffer(out.samples);
    src.loop = play.mode === "pattern";
    const gain = c.createGain();
    gain.gain.value = 0.8;
    src.connect(gain).connect(c.destination);
    src.start(when, offset / RATE);
    Object.assign(play, {src, start: when - offset / RATE, rows: out.rows, total: out.samples.length,
                         samples: out.samples, heights: out.heights, notes: out.notes, louds: out.louds,
                         voiceSounds: out.voiceSounds, insts: out.insts});
    src.onended = () => { if (play && play.src === src) stopPlayback(); };
}

// Mute or solo pressed while playing: carry on from the same moment with the new mix. (The player makes the same
// samples every time, so the music doesn't jump: only the tracks change.)
function remix() {
    if (!play) return;
    const old = play.src;
    playFrom((when, total) => {
        let at = Math.floor((when - play.start) * RATE);
        if (play.mode === "pattern") at %= total;
        if (at < 0 || at >= total) return null;   // just starting, or ending: leave it be
        old.onended = null;
        try { old.stop(when); } catch (e) { /* stopped already */ }
        return at;
    });
}

function followPlay() {
    if (!play) return;
    let at = (audioCtx.currentTime - play.start) * RATE;
    if (at >= 0) {
        if (play.mode === "pattern") at = at % play.total;
        let lo = 0, hi = play.rows.length - 1;
        while (lo < hi) {
            const mid = (lo + hi + 1) >> 1;
            if (play.rows[mid].at <= at) lo = mid;
            else hi = mid - 1;
        }
        if (lo !== play.lastRow) {
            play.lastRow = lo;
            const row = play.rows[lo];
            if (play.mode !== "pattern" && row.position !== view.pos) {
                view.pos = row.position;   // follow the song to its next pattern
                clampView();
                $("rows").value = pattern().length;
                renderOrder();
                renderGrid();
            }
            markPlaying(row);
            play.rowsSeen++;
        }
        followOled(at, play.rows[lo]);
        followStrip(at, play.rows[lo]);
    }
    requestAnimationFrame(followPlay);
}

function markPlaying(row) {
    const grid = $("grid");
    const old = grid.querySelector(".r.playing");
    if (old) old.classList.remove("playing");
    const showing = play.mode === "pattern" || row.position === view.pos;
    const el = grid.children[row.row];
    if (showing && el) {
        el.classList.add("playing");
        // Follow the music: keep the playing row in the middle of the grid.
        grid.scrollTop = Math.max(0, el.offsetTop - grid.offsetTop - grid.clientHeight / 2 + el.offsetHeight / 2);
    }
    document.querySelectorAll("#order li").forEach((li, pos) => {
        li.classList.toggle("playing", play.mode !== "pattern" && pos === row.position);
    });
    markBeat(showing ? row.row : -1, play.mode === "pattern" ? -1 : row.position);
}

function stopPlayback() {
    if (!play) return;
    try { play.src.stop(); } catch (e) { /* already stopped */ }
    play = null;
    drawOledStill();
    drawStripStill();
    const old = $("grid").querySelector(".r.playing");
    if (old) old.classList.remove("playing");
    document.querySelectorAll("#order li.playing").forEach(li => li.classList.remove("playing"));
    markBeat(-1);
    showWhere();
}

function previewInstrument(inst, code) {
    // Play one note of an instrument for a moment: a little song of its own, played by the same player.
    if (!inst) return;
    const rowSeconds = song.speed * 2.5 / song.bpm;
    const rows = Math.max(1, Math.min(256, Math.ceil(0.8 / rowSeconds)));
    const p = emptyPattern(rows);
    p[0][0] = [code, 1, null, null];
    playLittle({title: "", by: "", message: [], bpm: song.bpm, speed: song.speed, restart: 0, order: [0],
                instruments: {1: inst}, patterns: {0: p}});
}

// Play a little song once (an instrument's note, or a Help demo), fading out at the end.
function playLittle(s) {
    const out = Player.render(s);
    if (previewSrc) try { previewSrc.stop(); } catch (e) { /* done already */ }
    const c = ctx();
    const src = c.createBufferSource();
    src.buffer = toBuffer(out.samples);
    const g = c.createGain();
    const end = c.currentTime + out.samples.length / RATE;
    g.gain.setValueAtTime(0.8, c.currentTime);
    g.gain.setValueAtTime(0.8, Math.max(c.currentTime, end - 0.04));
    g.gain.linearRampToValueAtTime(0, end);
    src.connect(g).connect(c.destination);
    src.start();
    previewSrc = src;
}

// --- Keys in the pattern ---

// Where each key is on the keyboard (not which letter it makes), so it works on any keyboard layout.
const NOTE_KEYS = {
    KeyZ: 0, KeyS: 1, KeyX: 2, KeyD: 3, KeyC: 4, KeyV: 5, KeyG: 6, KeyB: 7, KeyH: 8, KeyN: 9, KeyJ: 10, KeyM: 11,
    Comma: 12, KeyL: 13, Period: 14, Semicolon: 15, Slash: 16,
    KeyQ: 12, Digit2: 13, KeyW: 14, Digit3: 15, KeyE: 16, KeyR: 17, Digit5: 18, KeyT: 19, Digit6: 20, KeyY: 21,
    Digit7: 22, KeyU: 23, KeyI: 24, Digit9: 25, KeyO: 26, Digit0: 27, KeyP: 28,
};

function editCell(fn) {
    change(() => {
        const p = pattern();
        const c = p[view.row][view.track] ? p[view.row][view.track].slice() : [0, 0, null, null];
        fn(c);
        p[view.row][view.track] = Song.isEmptyCell(c) ? null : c;
    }, {editor: false});
}

// Typing into the cursor's cell, the same from the keyboard and from the phone's note pad:
// a note (its code) with the instrument picked, === (stop), or the note cleared.
function typeNote(code) {
    if (code < 1 || code > 96) return;
    view.field = 0;
    const inst = song.instruments[view.inst] ? view.inst : 0;
    editCell(c => { c[0] = code; if (inst) c[1] = inst; });
    const playWith = inst || (pattern()[view.row][view.track] || [])[1];
    if (song.instruments[playWith]) previewInstrument(song.instruments[playWith], code);
    advance(view.step);
}

function typeStop() {
    view.field = 0;
    editCell(c => { c[0] = Song.STOP; c[1] = 0; });
    advance(view.step);
}

function clearField() {
    editCell(c => {
        if (view.field === 0) { c[0] = 0; c[1] = 0; }
        if (view.field === 1) c[1] = 0;
        if (view.field === 2) c[2] = null;
        if (view.field === 3) c[3] = null;
    });
    advance(view.step);
}

function setOctave(o) {
    view.octave = Math.max(0, Math.min(7, o));
    $("octave").value = view.octave;
    renderTryKeys();
    renderPad();
    scheduleSave();
}

function advance(rows) {
    const n = pattern().length;
    view.row = ((view.row + rows) % n + n) % n;
    view.typed = 0;
    markCursor();
}

function move(fn) {
    fn();
    view.typed = 0;
    view.sel = null;   // moving without Shift drops the selection
    clampView();
    markSel();
    markCursor();
}

// Empty every cell in a block.
function clearBox(b) {
    change(() => {
        const p = pattern();
        for (let r = b.top; r <= b.bottom; r++) for (let v = b.left; v <= b.right; v++) p[r][v] = null;
    }, {editor: false});
}

// Ctrl+C / Ctrl+X: copy (or cut) the selection; with nothing selected, the cursor's whole track in this pattern.
function copyBlock(cut) {
    const p = pattern();
    const b = selBox() || {top: 0, bottom: p.length - 1, left: view.track, right: view.track};
    clipboard = [];
    for (let r = b.top; r <= b.bottom; r++) clipboard.push(clone(p[r].slice(b.left, b.right + 1)));
    if (cut) clearBox(b);
    status((cut ? "Cut " : "Copied ") + describeBox(b) + ": Ctrl+V pastes it at the cursor.");
}

// Ctrl+V: the copied block goes in with its top left corner at the cursor (anything past the edges is left out).
function pasteBlock() {
    if (!clipboard) return status("Nothing copied yet: select some cells (Shift+arrows, or drag) and press Ctrl+C.", true);
    change(() => {
        const p = pattern();
        clipboard.forEach((cells, i) => cells.forEach((cell, j) => {
            if (view.row + i < p.length && view.track + j < 4) p[view.row + i][view.track + j] = clone(cell);
        }));
    }, {editor: false});
    status("Pasted " + clipboard.length + " rows of " + clipboard[0].length + (clipboard[0].length > 1 ? " tracks" : " track") +
           " at row " + view.row + ", track " + (view.track + 1) + ".");
}

// Ctrl+Up/Down: every note in the selection (or the note under the cursor) up or down `by` semitones.
function transpose(by) {
    const p = pattern();
    const b = selBox() || {top: view.row, bottom: view.row, left: view.track, right: view.track};
    let notes = 0, outside = 0;
    for (let r = b.top; r <= b.bottom; r++) {
        for (let v = b.left; v <= b.right; v++) {
            const c = p[r][v];
            if (!c || c[0] < 1 || c[0] > 96) continue;   // no note here, or === (stop)
            notes++;
            if (c[0] + by < 1 || c[0] + by > 96) outside++;
        }
    }
    if (!notes) return status("No notes to move here: select some (Shift+arrows, or drag), or put the cursor on a note.", true);
    if (outside) {
        return status("Can't: " + outside + (outside > 1 ? " notes" : " note") + " would go " +
                      (by > 0 ? "above B-7, the highest" : "below C-0, the lowest") + ".", true);
    }
    change(() => {
        const q = pattern();
        for (let r = b.top; r <= b.bottom; r++) {
            for (let v = b.left; v <= b.right; v++) {
                const c = q[r][v];
                if (c && c[0] >= 1 && c[0] <= 96) q[r][v] = [c[0] + by, c[1], c[2], c[3]];
            }
        }
    }, {editor: false});
    if (notes === 1 && !selBox()) {   // one note: hear it
        const c = pattern()[view.row][view.track];
        const inst = song.instruments[c[1]] || song.instruments[view.inst];
        if (inst) previewInstrument(inst, c[0]);
    }
    status("Moved " + notes + (notes > 1 ? " notes " : " note ") + (by > 0 ? "up " : "down ") +
           (Math.abs(by) === 12 ? "an octave." : "a semitone."));
}

function gridKey(e) {
    const k = e.key, p = pattern();
    // Shift + a move: stretch the selection
    const n = p.length, r = view.row, v = view.track;
    const to = {
        ArrowUp: [Math.max(0, r - 1), v], ArrowDown: [Math.min(n - 1, r + 1), v],
        ArrowLeft: [r, Math.max(0, v - 1)], ArrowRight: [r, Math.min(3, v + 1)],
        PageUp: [Math.max(0, r - 16), v], PageDown: [Math.min(n - 1, r + 16), v], Home: [0, v], End: [n - 1, v],
    }[k];
    if (e.shiftKey && to) return select(to[0], to[1]);
    if (k === "Escape") return move(() => {});
    if (k === "Delete" && selBox()) return clearBox(selBox());
    if (k === "ArrowUp") return move(() => { view.row = (view.row - 1 + p.length) % p.length; });
    if (k === "ArrowDown") return move(() => { view.row = (view.row + 1) % p.length; });
    if (k === "ArrowLeft") return move(() => {
        if (--view.field < 0) { view.field = 3; view.track = (view.track + 3) % 4; }
    });
    if (k === "ArrowRight") return move(() => {
        if (++view.field > 3) { view.field = 0; view.track = (view.track + 1) % 4; }
    });
    if (k === "Tab") return move(() => { view.track = (view.track + (e.shiftKey ? 3 : 1)) % 4; view.field = 0; });
    if (k === "PageUp") return move(() => { view.row = Math.max(0, view.row - 16); });
    if (k === "PageDown") return move(() => { view.row = Math.min(p.length - 1, view.row + 16); });
    if (k === "Home") return move(() => { view.row = 0; });
    if (k === "End") return move(() => { view.row = p.length - 1; });
    if (k === "Delete") return clearField();
    if (k === "Insert") {
        change(() => {
            for (let r = p.length - 1; r > view.row; r--) p[r][view.track] = p[r - 1][view.track];
            p[view.row][view.track] = null;
        }, {editor: false});
        return;
    }
    if (k === "Backspace") {
        if (view.row === 0) return;
        change(() => {
            for (let r = view.row - 1; r < p.length - 1; r++) p[r][view.track] = p[r + 1][view.track];
            p[p.length - 1][view.track] = null;
            view.row--;
        }, {editor: false});
        return;
    }
    if (view.field === 0) {
        if (e.code === "Digit1" || e.code === "Backquote") return typeStop();
        if (e.code in NOTE_KEYS) return typeNote(view.octave * 12 + NOTE_KEYS[e.code] + 1);
        return false;
    }
    if (view.field === 1 && /^[0-9]$/.test(k)) {
        editCell(c => { c[1] = (c[1] % 10) * 10 + Number(k); });
        if (++view.typed >= 2) advance(view.step);
        return;
    }
    if (view.field === 2 && /^[0-9]$/.test(k)) {
        editCell(c => {
            let v = ((c[2] === null ? 0 : c[2]) % 10) * 10 + Number(k);
            if (v > 64) v = Number(k);
            c[2] = v;
        });
        if (++view.typed >= 2) advance(view.step);
        return;
    }
    if (view.field === 3 && /^[0-9a-fA-F]$/.test(k)) {
        editCell(c => { c[3] = (c[3] || "000").slice(1) + k.toUpperCase(); });
        if (++view.typed >= 3) advance(view.step);
        return;
    }
    return false;
}

document.addEventListener("keydown", e => {
    if ($("help").open || $("importbox").open || $("beatswarn").open) return;   // a box is open: its own keys (Esc closes it)
    const t = e.target;
    if (t.matches("input, select, textarea")) {
        if (e.key === "Escape" || (e.key === "Enter" && t.tagName === "INPUT")) { t.blur(); $("grid").focus(); }
        return;
    }
    if (e.ctrlKey || e.metaKey) {
        const k = e.key.toLowerCase(), inGrid = document.activeElement === $("grid");
        if (k === "z" && !e.shiftKey) { e.preventDefault(); undo(); }
        else if (k === "y" || (k === "z" && e.shiftKey)) { e.preventDefault(); redo(); }
        else if (inGrid && (k === "c" || k === "x")) { e.preventDefault(); copyBlock(k === "x"); }
        else if (inGrid && k === "v") { e.preventDefault(); pasteBlock(); }
        else if (inGrid && (e.key === "ArrowUp" || e.key === "ArrowDown")) {
            e.preventDefault();
            transpose((e.key === "ArrowUp" ? 1 : -1) * (e.shiftKey ? 12 : 1));
        }
        return;
    }
    if (/^F[1-7]$/.test(e.key)) {
        e.preventDefault();
        setOctave(Number(e.key[1]));
        status("Octave " + view.octave);
        return;
    }
    if (e.key === " ") {
        e.preventDefault();
        if (play) stopPlayback();
        else startPlayback(e.shiftKey ? "here" : "pattern");
        return;
    }
    if (document.activeElement === $("grid") && !e.altKey) {
        if (gridKey(e) !== false) e.preventDefault();
    }
});

// --- Buttons and boxes ---

function download(data, name, type) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([data], {type: type}));
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
}

// --- Share: the song in a link, and a QR code of it (share.js packs it) ---
// Nothing is uploaded: the whole song is inside the link. A phone's camera reads the QR code and opens the link;
// on a phone the page shows just the song, with a button to send the link on to a computer.

let shareLink = "";

async function openShare() {
    const result = check();
    if (result.error) return status("Fix this first: " + result.error, true);
    const text = await Share.pack(result.song);
    shareLink = Share.link(text);
    const code = Share.qr(text);
    const canvas = $("shareqr");
    $("sharebig").hidden = !!code;
    canvas.hidden = !code;
    if (code) {
        // As big as fits in the box with its words, in whole dots: a white border 4 dots wide round it, as QR
        // codes need.
        const n = code.getModuleCount(), around = n + 8;
        // (The box is at most 900 wide, less its padding; and its words and button need about 190 of the height.)
        const room = Math.min(Math.min(window.innerWidth * 0.9, 900) - 60, window.innerHeight * 0.88 - 190);
        const dot = Math.max(2, Math.floor(room / around));
        canvas.width = canvas.height = around * dot;
        canvas.style.width = canvas.style.height = around * dot + "px";
        const c = canvas.getContext("2d");
        c.fillStyle = "#fff";
        c.fillRect(0, 0, canvas.width, canvas.height);
        c.fillStyle = "#000";
        for (let y = 0; y < n; y++) {
            for (let x = 0; x < n; x++) {
                if (code.isDark(y, x)) c.fillRect((x + 4) * dot, (y + 4) * dot, dot, dot);
            }
        }
    }
    $("sharebox").showModal();
}

async function copyLink(link, said) {
    try {
        await navigator.clipboard.writeText(link);
        status(said);
        return true;
    } catch (e) {
        status("The browser wouldn't copy it: use the QR code, or Save song.py.", true);
        return false;
    }
}

// A link with a song in it (#1...): open the song. Undo brings back the one you had.
async function openLink() {
    const hash = location.hash;
    if (hash.length < 3) return;
    let s;
    try {
        s = await Share.unpack(hash.slice(1));
    } catch (e) {
        return status("Couldn't open the song in this link: " + e.message, true);
    }
    stopPlayback();
    change(() => { song = s; view.pos = 0; view.row = 0; view.inst = instNumbers()[0] || 1; });
    status("Opened " + (s.title || "the song") + " from the link. Undo brings back the song you had.");
    warnIfTracker();
    if (window.matchMedia("(hover: none) and (pointer: coarse)").matches && !phoneDismissed) {
        showPhone(s);   // a phone or tablet: just the song, and the link to send on (it stays in the address)
    } else {
        // The song is in the tracker now (and kept in the browser): take it out of the address, so reloading
        // the page doesn't open it again over your changes.
        history.replaceState(null, "", location.pathname + location.search);
    }
}

let phoneDismissed = false;

function showPhone(s) {
    $("phonetitle").textContent = s.title || "A Techno:bit song";
    $("phoneby").textContent = s.by ? "by " + s.by : "";
    $("phonemsg").textContent = s.message.join(" ");
    $("phone").hidden = false;
    // The rest of the page goes away meanwhile: the tracker is wider than a phone, and the phone's browser would
    // make the page that wide, with the song's page cut off at the side.
    document.body.classList.add("phonemode");
}

async function sendLink() {
    const link = location.href;
    const title = "Techno:bit song: " + (song.title || "my song");
    if (navigator.share) {
        try {
            await navigator.share({title, text: title + " (open the link on a computer)", url: link});
            return;
        } catch (e) {
            if (e.name === "AbortError") return;   // closed the share menu
        }
    }
    if (await copyLink(link, "Link copied.")) {
        alert("The link is copied: paste it into an email or message to yourself, and open it on your computer.");
    }
}

// --- The OLED screen (optional) ---
// A little screen on the micro:bit (pins 19 and 20) can show the song as it plays: single/player/oled.py does it
// on the board. Which effects, if any, is a setting of this page (kept in the browser, not in the song). Only the
// effect picked goes on the board: board_oled.js has a ready-made shortened oled.py for each choice. The pretend
// screen here is drawn by oled.js, a copy of oled.py's drawing (single/tools/check_oled.py checks they match).

const oled = {fx: "", flash: false, track: 4};

function loadOled() {
    try {
        Object.assign(oled, JSON.parse(localStorage.getItem(OLED_STORE)) || {});
    } catch (e) { /* nothing saved */ }
    if (!BOARD_OLED[oled.fx] && oled.fx) oled.fx = "";
    $("oledfx").value = oled.fx;
    $("oledflash").checked = oled.flash;
    $("oledtrack").value = String(oled.track);
    $("oledon").hidden = !oled.fx;
}

function saveOled() {
    oled.fx = $("oledfx").value;
    oled.flash = $("oledflash").checked;
    oled.track = Number($("oledtrack").value);
    $("oledon").hidden = !oled.fx;
    if (oled.fx && strip.fx) {   // one extra at a time: the screen, so the strip goes off
        $("stripfx").value = "";
        saveStrip();
    }
    try { localStorage.setItem(OLED_STORE, JSON.stringify(oled)); } catch (e) { /* not kept: fine */ }
    if (play) play.screen = makeOled(play.song);
    renderMeter();
}

// The board copy's name in board_oled.js, and its text (with the flash's track set): null when it's off.
function oledKey() {
    return oled.fx + (oled.flash ? "+flash" : "");
}

function oledFile() {
    if (!oled.fx) return null;
    const text = BOARD_OLED[oledKey()];
    return oled.flash ? text.replace("FLASH_TRACK=4", "FLASH_TRACK=" + oled.track) : text;
}

function makeOled(s) {
    return oled.fx ? Oled.make(s, oled.fx, oled.flash ? oled.track : 0) : null;
}

// While the song plays: what the board's screen would do at this moment (sample "at", in this row).
function followOled(at, row) {
    const screen = play.screen;
    if (!screen) return;
    const ms = performance.now();
    const effect = screen.effect;
    const number = play.song.order[row.position];
    const frames = play.heights.length / 4;
    const frame = Math.max(1, Math.min(Math.floor(at / 32), frames - 1)), f = frame * 4;   // the frame playing now
    if (play.rowsSeen !== play.oledRow) {   // a new row
        play.oledRow = play.rowsSeen;
        if (screen.flashTrack) {
            const cell = play.song.patterns[number][row.row][screen.flashTrack - 1];
            screen.beat(cell ? cell[0] : 0);
        }
        if (effect === "tracker") {
            screen.place(row.position, number);
            screen.tracker(number, row.row);
        }
    }
    const every = {bars: screen.BARS_EVERY, notes: screen.NOTES_EVERY}[effect] || screen.PICTURE_EVERY;
    if (effect !== "tracker" && ms - play.barsAt >= every) {
        play.barsAt = ms;
        screen.place(row.position, number);
        if (effect === "bars") screen.bars(play.heights.subarray(f, f + 4));
        else if (effect === "notes") screen.notes(play.notes.subarray(f, f + 4));
        else if (effect === "waves") {
            screen.waves(play.voiceSounds.slice(f, f + 4), Array.from(play.louds.subarray(f, f + 4), n => n / 4096));
        } else if (effect === "scope") {
            screen.scope(play.samples.subarray(f * 8 - 32, f * 8), play.samples.subarray(f * 8, f * 8 + 32));
        }
    }
    if (screen.flashTrack && ms - play.fadeAt >= screen.FLASH_EVERY) {
        play.fadeAt = ms;
        screen.fade();
    }
    paintOled(screen);
}

// Not playing: the screen as it would be at the cursor (the tracker view), or just the title.
function drawOledStill() {
    if (!oled.fx) return;
    const result = check();
    if (result.error) return;
    const s = result.song;
    const screen = makeOled(s);
    const number = s.order[view.pos];
    screen.place(view.pos, number);
    if (screen.effect === "tracker" && s.patterns[number]) screen.tracker(number, Math.min(view.row, s.patterns[number].length - 1));
    paintOled(screen);
}

// The pages onto the canvas: yellow dots on the top two pages, blue below, dimmer when the brightness is low.
function paintOled(screen) {
    const canvas = $("oled"), c = canvas.getContext("2d");
    const image = c.createImageData(128, 64), d = image.data;
    const glow = 0.35 + 0.65 * screen.bright / 255;
    for (let p = 0; p < 8; p++) {
        const colour = p < 2 ? [255, 214, 40] : [90, 190, 255];
        const page = screen.pages[p];
        for (let x = 0; x < 128; x++) {
            for (let bit = 0; bit < 8; bit++) {
                const i = ((p * 8 + bit) * 128 + x) * 4;
                const on = page[x] >> bit & 1;
                d[i] = on ? colour[0] * glow : 0;
                d[i + 1] = on ? colour[1] * glow : 0;
                d[i + 2] = on ? colour[2] * glow : 0;
                d[i + 3] = 255;
            }
        }
    }
    c.putImageData(image, 0, 0);
}

// --- The LED strip (optional) ---
// A strip of up to 30 lights on pin 1 can light up with the song: single/player/strip.py does it, with one effect
// (a level meter, a note rainbow or track lights). Only the effect picked goes on the board: board_strip.js has a
// shortened strip.py for each, and the number of lights is set in its LEDS line. The pretend strip here is lit by
// strip.js, a copy of strip.py's colours (single/tools/check_strip.py checks they match). One extra at a time: picking
// the strip turns the OLED screen off, and the other way round (both at once can be too much for the board).

const strip = {fx: "", leds: 30};

function loadStrip() {
    try {
        Object.assign(strip, JSON.parse(localStorage.getItem(STRIP_STORE)) || {});
    } catch (e) { /* nothing kept: the defaults */ }
    if (!BOARD_STRIP[strip.fx] && strip.fx) strip.fx = "";
    if (strip.fx && oled.fx) strip.fx = "";
    $("stripfx").value = strip.fx;
    $("stripleds").value = String(strip.leds);
    $("stripon").hidden = !strip.fx;
    drawStripStill();
}

function saveStrip() {
    strip.fx = $("stripfx").value;
    strip.leds = numberIn($("stripleds").value, 1, 30, 30);
    $("stripleds").value = String(strip.leds);   // show the number used (400 -> 30, -4 -> 1)
    $("stripon").hidden = !strip.fx;
    if (strip.fx && oled.fx) {   // one extra at a time: the strip, so the screen goes off
        $("oledfx").value = "";
        saveOled();
    }
    try { localStorage.setItem(STRIP_STORE, JSON.stringify(strip)); } catch (e) { /* not kept: fine */ }
    if (play) play.lights = makeStrip();
    renderMeter();
}

// The board's strip.py for the effect picked, with the number of lights set: null when it's off.
function stripFile() {
    if (!strip.fx) return null;
    return BOARD_STRIP[strip.fx].replace("LEDS=30", "LEDS=" + strip.leds);
}

function makeStrip() {
    return strip.fx ? Strip.make(strip.fx, strip.leds) : null;
}

// While the song plays: the rainbow moves on each new row; the meter and track lights look every 30 ms, as on the board.
function followStrip(at, row) {
    const lights = play.lights;
    if (!lights) return;
    if (lights.effect === "rainbow") {
        if (play.rowsSeen === play.lightsRow) return;
        play.lightsRow = play.rowsSeen;
        lights.rainbow(play.song.patterns[play.song.order[row.position]][row.row].map(cell => (cell ? cell[0] : 0)));
    } else {
        const ms = performance.now();
        if (ms - play.lightsAt < lights.EVERY) return;
        play.lightsAt = ms;
        const frames = play.notes.length / 4;
        const f = Math.max(1, Math.min(Math.floor(at / 32), frames - 1)) * 4;
        const levels = Array.from(play.louds.subarray(f, f + 4), n => n / 4096);
        if (lights.effect === "meter") lights.meter(play.notes.subarray(f, f + 4), levels);
        else lights.tracks(play.notes.subarray(f, f + 4), play.insts.subarray(f, f + 4), levels);
    }
    paintStrip(lights.colours);
}

function drawStripStill() {
    if (strip.fx) paintStrip(new Array(strip.leds).fill([0, 0, 0]));
}

// The lights, made brighter here (the board keeps them dim, at most 32 of 255): an unlit light is dark grey.
function paintStrip(colours) {
    const box = $("strip");
    while (box.children.length > colours.length) box.lastChild.remove();
    while (box.children.length < colours.length) box.appendChild(document.createElement("span"));
    colours.forEach(([r, g, b], i) => {
        const lit = r || g || b, up = v => Math.min(255, v * 8);
        box.children[i].style.background = lit ? "rgb(" + up(r) + "," + up(g) + "," + up(b) + ")" : "";
        box.children[i].style.boxShadow = lit ? "0 0 6px rgb(" + up(r) + "," + up(g) + "," + up(b) + ")" : "";
    });
}

// --- To the micro:bit ---
// The board needs one .hex file: MicroPython with two files inside it, the player (main.py) and the song
// (song.bin). MicroPython copies them into its file system, and runs main.py when the board starts. The hex
// is the same, byte for byte, as the one C:\bin\microbit_flash.py makes on the PC. The libraries that build
// it and send it are the micro:bit Educational Foundation's (lib/: python.microbit.org uses them too).

let usb = null;        // the paired micro:bit (WebUSB: Chrome and Edge only)
let sending = false;   // a send is under way: a second press waits for it

// Load a script when it's first needed (MicroPython's hex is 1.2 MB: no need to load it to write a song).
function loadScript(src) {
    return new Promise((ok, fail) => {
        const s = document.createElement("script");
        s.src = src;
        s.onload = ok;
        s.onerror = () => fail(new Error("couldn't load " + src));
        document.head.appendChild(s);
    });
}

// The song as a .hex for the micro:bit V2, or an error saying what's wrong.
async function boardHex() {
    const result = check();
    if (result.error) throw new Error("fix this first: " + result.error);
    if (typeof MICROPYTHON_HEX === "undefined") await loadScript("lib/micropython_hex.js");
    const files = new MicrobitLib.MicropythonFsHex(MICROPYTHON_HEX);
    try {
        files.write("main.py", BOARD_PLAYER);
        files.write("song.bin", result.bin);
        const screenFile = oledFile();
        if (screenFile) files.write("oled.py", screenFile);
        const lightsFile = stripFile();
        if (lightsFile) files.write("strip.py", lightsFile);
        return files.getIntelHex();
    } catch (e) {
        if (/space/i.test(e.message)) {   // "There is no storage space left", "Not enough space for ..."
            throw new Error("the song is too big for the micro:bit's 20 KB of files (see files % at the top)");
        }
        throw e;
    }
}

async function saveHex() {
    try {
        download(await boardHex(), fileName() + ".hex", "application/octet-stream");
        status("Saved " + fileName() + ".hex: copy it onto the MICROBIT drive. The song plays when it's copied; " +
               "A pauses it, B stops it; B again starts it from the beginning.");
    } catch (e) {
        status("Couldn't make the .hex: " + e.message, true);
    }
}

async function sendToBoard() {
    if (sending) return;
    if (!navigator.usb) {
        return status("This browser can't send to a micro:bit (Chrome and Edge can): press Download .hex " +
                      "and copy the file onto the MICROBIT drive instead.", true);
    }
    const result = check();   // a song that won't compile: say so before asking for the board
    if (result.error) return status("Fix this first: " + result.error, true);
    sending = true;
    $("send").disabled = true;
    try {
        if (!usb) usb = MicrobitLib.createUSBConnection();
        if (usb.status !== "Connected") {
            status("Pick your micro:bit in the box the browser shows (the first time only)…");
            await usb.connect();
        }
        status("Making the .hex…");
        const hex = await boardHex();
        await usb.flash(async version => {
            if (version !== "V2") throw new Error("this micro:bit is a V1: the player needs a micro:bit V2 (it has a speaker)");
            return hex;
        }, {
            partial: true,   // send only what changed since last time: quicker
            progress: (stage, done) => {
                if (done !== undefined) status("Sending to the micro:bit… " + Math.round(done * 100) + "%");
            },
        });
        status("Sent: the micro:bit is playing " + (song.title || "the song") +
               ". A pauses it, B stops it; B again starts it from the beginning.");
    } catch (e) {
        if (e.code === "no-device-selected") status("No micro:bit picked: nothing sent.");
        else status("Couldn't send it: " + e.message + ". Check the USB cable, close any other page using the " +
                    "micro:bit (python.microbit.org, MakeCode), and try again, or use Download .hex.", true);
    } finally {
        sending = false;
        $("send").disabled = false;
    }
}

// --- Importing a .mod or .xm (import.js reads it) ---

let importing = null;   // the file being imported: {module, name}

function showImport(module, name) {
    importing = {module, name};
    const patterns = new Set(module.order).size;
    const count = (n, what) => n + " " + what + (n === 1 ? "" : "s");
    $("impabout").textContent = name + ": " + (module.format === "XM" ? "an XM" : "a MOD") + " file" +
        (module.title ? ', "' + module.title + '"' : "") + ", " + count(module.channels, "channel") + ", " +
        count(patterns, "pattern") + ", " + count(module.order.length, "position") + " in the order list, " +
        count(Object.keys(module.instruments).length, module.format === "MOD" ? "sample" : "instrument") + ".";
    const counts = Importer.busy(module), ticked = Importer.busiest(module);
    const div = $("impchannels");
    div.innerHTML = "";
    counts.forEach((n, c) => {
        const label = document.createElement("label");
        const box = document.createElement("input");
        box.type = "checkbox";
        box.value = c;
        box.checked = ticked.includes(c) && n > 0;
        box.onchange = () => {
            const on = div.querySelectorAll("input:checked").length;
            $("impwarn").textContent = on > 4 ? "4 at most: untick one first." : "";
            if (on > 4) box.checked = false;
        };
        label.append(box, "Channel " + (c + 1) + ": " + n + (n === 1 ? " note" : " notes"));
        if (!n) label.className = "quiet";
        div.appendChild(label);
    });
    $("impwarn").textContent = "";
    showImportStep("impchoose");
}

// The Import box's steps: impintro (what it is, pick a file), impchoose (channels), impinsts, impdone.
function showImportStep(id) {
    for (const step of ["impintro", "impchoose", "impinsts", "impdone"]) $(step).hidden = step !== id;
    $("impabout").hidden = id === "impintro";
    $("importbox").classList.toggle("wide", id === "impinsts");
    if (!$("importbox").open) $("importbox").showModal();
}

// The songs in mods/ to try Import on (CityXen's: free to use with credit).
const IMPORT_EXAMPLES = [["aardvark_anomaly.mod", "Aardvark Anomaly"], ["covid19-sux.mod", "COVID-19 Sux!"],
                         ["deadline_returns.mod", "Deadline Returns"], ["helmetguy3.mod", "Helmet Guy"]];

function readImport(bytes, name) {
    try {
        showImport(Importer.read(bytes, name), name);
    } catch (err) {
        $("impwarn0").textContent = "Couldn't import " + name + ": " + err.message;
        showImportStep("impintro");
    }
}

// Our instruments to choose from, for a sample: every set's, by name. A kind (from Importer.guess) picks the
// first one with that name, looking in the basic drum kit, then the melody and bass sets, then the rest.
function standinChoices() {
    const list = [];
    SETS.forEach((set, s) => setInstruments(set).forEach((inst, i) => list.push({set: s, i, inst, label: set.name})));
    return list;
}

function standinFor(kind, list) {
    const order = [0, 2, 3, 1, 4];
    for (const s of order) {
        const hit = list.find(c => c.set === s && c.inst.name === kind);
        if (hit) return hit;
    }
    return list.find(c => c.inst.name === "lead") || list[0];
}

// Play a sample as the original song plays it, on a note: looping ones go round for a moment.
function playSample(module, number, note) {
    const inst = module.instruments[number];
    const sample = Importer.sampleFor(inst, note);
    if (!sample || !sample.length) return status("That sample has no sound in the file.", true);
    const {pcm, loopStart, loopLength} = Importer.samplePcm(module, sample);
    if (!pcm.length) return;
    let rate = Importer.sampleRate(module, sample, note);
    while (rate > 384000) rate /= 2;   // what Web Audio allows (an octave out, at the very top or bottom)
    while (rate < 3000) rate *= 2;
    const a = ctx();
    if (previewSrc) try { previewSrc.stop(); } catch (e) { /* done already */ }
    const buffer = a.createBuffer(1, pcm.length, rate);
    buffer.getChannelData(0).set(pcm);
    const src = a.createBufferSource(), gain = a.createGain();
    src.buffer = buffer;
    const seconds = Math.min(2, loopLength >= 16 ? 1.5 : pcm.length / rate);
    if (loopLength >= 16) {
        src.loop = true;
        src.loopStart = loopStart / rate;
        src.loopEnd = (loopStart + loopLength) / rate;
    }
    gain.gain.value = 0.5 * (sample.volume === undefined ? 1 : sample.volume / 64);
    gain.gain.setValueAtTime(gain.gain.value, a.currentTime + seconds - 0.1);
    gain.gain.linearRampToValueAtTime(0, a.currentTime + seconds);
    src.connect(gain).connect(a.destination);
    src.start();
    src.stop(a.currentTime + seconds);
    previewSrc = src;
}

// Step 2: a row for each instrument the picked channels play, with a guess of ours for it.
function showInstrumentStep() {
    const picked = [...$("impchannels").querySelectorAll("input:checked")].map(b => Number(b.value)).sort((a, b) => a - b);
    if (!picked.length) return ($("impwarn").textContent = "Tick at least one channel.");
    const module = importing.module;
    importing.picked = picked;
    importing.list = standinChoices();
    importing.rows = [];
    const tbody = $("impinsttable").querySelector("tbody");
    tbody.innerHTML = "";
    for (const used of Importer.instrumentsUsed(module, picked)) {
        const g = Importer.guess(module, used.number, used.mostNote);
        const tr = document.createElement("tr");
        const name = document.createElement("td");
        name.className = "name";
        name.innerHTML = two(used.number) + " " + escapeHtml(used.name || "(no name)") + " <small>" + used.notes +
            (used.notes === 1 ? " note" : " notes") + "</small>";
        name.title = "Guessed from " + g.why + (g.hz ? "; its pitch: " + g.hz + " Hz on " + Song.noteName(used.mostNote) : "");
        const hear = document.createElement("td");
        const orig = document.createElement("button");
        orig.textContent = "▶ original";
        orig.title = "Hear the sample, on " + Song.noteName(used.mostNote) + " (the note the song plays it on most)";
        orig.onclick = () => playSample(module, used.number, used.mostNote);
        hear.appendChild(orig);
        const pick = document.createElement("select");
        const square = new Option("plain square", "square");
        pick.add(square);
        let group = null, lastSet = -1;
        importing.list.forEach((c, k) => {
            if (c.set !== lastSet) {
                group = document.createElement("optgroup");
                group.label = c.label;
                pick.appendChild(group);
                lastSet = c.set;
            }
            group.appendChild(new Option(c.inst.name, k));
        });
        pick.value = importing.list.indexOf(standinFor(g.kind, importing.list));
        const shift = document.createElement("select");
        const octaves = k => (Math.abs(k) === 12 ? " (an octave " : " (two octaves ") + (k > 0 ? "up)" : "down)");
        for (let k = -24; k <= 24; k++) shift.add(new Option((k > 0 ? "+" : "") + k + (k % 12 || !k ? "" : octaves(k)), k));
        shift.value = g.shift;
        const drum = document.createElement("input");
        drum.type = "checkbox";
        drum.checked = g.drum;
        shift.disabled = drum.checked;
        drum.onchange = () => { shift.disabled = drum.checked; };
        pick.onchange = () => {
            const c = importing.list[pick.value];
            drum.checked = !!c && Importer.DRUMS.includes(c.inst.name);
            shift.disabled = drum.checked;
        };
        const ours = document.createElement("button");
        ours.textContent = "▶ ours";
        const row = {number: used.number, mostNote: used.mostNote, pick, shift, drum};
        ours.title = "Hear ours, as it will play";
        ours.onclick = () => {
            const choice = rowChoice(row);
            previewInstrument(choice.inst || {name: "square", wave: [0, 50], volume: null, pitch: null, duty: null},
                              choice.drum ? 49 : Math.max(1, Math.min(96, used.mostNote + choice.shift)));
        };
        importing.rows.push(row);
        const cells = [name, hear, pick, shift, drum, ours].map(el => {
            if (el.tagName === "TD") return el;
            const td = document.createElement("td");
            td.appendChild(el);
            return td;
        });
        tr.append(...cells);
        tbody.appendChild(tr);
    }
    if (!importing.rows.length) {
        const tr = document.createElement("tr");
        tr.innerHTML = "<td colspan=6>These channels don't play any samples.</td>";
        tbody.appendChild(tr);
    }
    $("impwarn2").textContent = "";
    showImportStep("impinsts");
}

// What a row of the instrument step says: {inst (ours, or null for a plain square), shift, drum, standin}.
function rowChoice(row) {
    const c = row.pick.value === "square" ? null : importing.list[row.pick.value];
    return {inst: c ? c.inst : null, shift: row.drum.checked ? 0 : Number(row.shift.value), drum: row.drum.checked,
            standin: c ? c.inst.name : "a plain square"};
}

function doImport() {
    const picked = importing.picked;
    const choices = {};
    for (const row of importing.rows) choices[row.number] = rowChoice(row);
    let result;
    try {
        result = Importer.toSong(importing.module, picked, choices);
        Song.readText(Song.writeText(result.song), importing.name);   // the checks a saved song gets
    } catch (e) {
        $("impwarn2").textContent = "Couldn't import it: " + e.message;
        return;
    }
    stopPlayback();
    if (previewSrc) try { previewSrc.stop(); } catch (e) { /* done already */ }
    change(() => {
        song = result.song;
        if (!song.title) song.title = importing.name.replace(/\.(mod|xm)$/i, "");
        view.pos = 0;
        view.row = 0;
        view.sel = null;
        view.inst = instNumbers()[0] || 1;
    });
    const ul = $("impreport");
    ul.innerHTML = "";
    const lines = [(picked.length === 1 ? "Track 1 is its channel " : "Tracks 1-" + picked.length + " are its channels ") +
                   picked.map(c => c + 1).join(", ") + "."]
        .concat(Importer.reportLines(result.report), ["Undo brings back the song you had."]);
    for (const line of lines) {
        const li = document.createElement("li");
        li.textContent = line;
        ul.appendChild(li);
    }
    showImportStep("impdone");
    status("Imported " + importing.name + ": press ▶ Song to hear it.");
    $("importbox").addEventListener("close", warnIfTracker, {once: true});   // after you've read the import's report
}

function fileName() {
    return (song.title.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "") || "song");
}

function setUp() {
    for (let o = 0; o <= 7; o++) $("octave").add(new Option(o, o));
    for (let s = 0; s <= 8; s++) $("step").add(new Option(s, s));
    SETS.forEach((set, i) => $("sets").add(new Option(set.name, i)));
    fillEffects($("effects"));
    fillEffects($("helpeffects"));
    // Help
    $("helpbtn").onclick = () => { stopPlayback(); $("help").showModal(); };
    $("helpclose").onclick = () => $("help").close();
    $("help").addEventListener("close", () => { if (previewSrc) try { previewSrc.stop(); } catch (e) { /* done */ } });
    document.querySelectorAll("#help [data-note]").forEach(b => {
        b.onclick = () => previewInstrument(demoSong([]).instruments[1], Song.noteCode(b.dataset.note));
    });
    document.querySelectorAll("#help [data-demo]").forEach(b => { b.onclick = () => playDemo(b.dataset.demo); });

    // Any button gives the keyboard back to the pattern afterwards, so Space and the note keys keep working.
    document.addEventListener("click", e => {
        if (e.target.closest("button, #order li, #instruments li")) setTimeout(() => $("grid").focus(), 0);
    });
    // Click a cell to put the cursor there; drag (or Shift+click) to select a block.
    let dragging = false;
    $("grid").addEventListener("mousedown", e => {
        const d = e.target.dataset;
        if (!d || d.f === undefined) return;
        if (e.shiftKey) return select(Number(d.r), Number(d.v));
        view.row = Number(d.r);
        view.track = Number(d.v);
        view.field = Number(d.f);
        view.typed = 0;
        view.sel = null;
        dragging = true;
        markSel();
        markCursor();
    });
    $("grid").addEventListener("mouseover", e => {
        const d = e.target.dataset;
        if (!dragging || !(e.buttons & 1) || !d || d.f === undefined) return;
        const r = Number(d.r), v = Number(d.v);
        if (selBox() || r !== view.row || v !== view.track) select(r, v);
    });
    window.addEventListener("mouseup", () => { dragging = false; });

    $("title").onchange = e => change(() => { song.title = e.target.value.trim(); });
    $("by").onchange = e => change(() => { song.by = e.target.value.trim(); });
    $("bpm").onchange = e => change(() => { song.bpm = numberIn(e.target.value, 32, 255, 125); });
    $("speed").onchange = e => change(() => { song.speed = numberIn(e.target.value, 1, 31, 6); });
    $("octave").onchange = e => setOctave(Number(e.target.value));
    $("step").onchange = e => { view.step = Number(e.target.value); scheduleSave(); };

    $("new").onclick = () => {
        if (!confirm("Start a new song? (Undo brings this one back.)")) return;
        change(() => { song = newSong(); view.pos = 0; view.row = 0; view.inst = 1; });
        status("A new song: 5 instruments to start with; add more from the sets.");
    };
    $("open").onclick = () => $("file").click();
    $("import").onclick = () => {
        $("impwarn0").textContent = "";
        $("impexample").value = "";
        showImportStep("impintro");
    };
    $("impfile").onclick = () => $("modfile").click();
    $("modfile").onchange = e => {
        const file = e.target.files[0];
        e.target.value = "";
        if (!file) return;
        file.arrayBuffer().then(buffer => readImport(new Uint8Array(buffer), file.name));
    };
    IMPORT_EXAMPLES.forEach(([file, title]) => $("impexample").add(new Option(title, file)));
    $("impexample").onchange = e => {
        const file = e.target.value;
        if (!file) return;
        fetch("mods/" + file).then(r => {
            if (!r.ok) throw new Error(r.status);
            return r.arrayBuffer();
        }).then(buffer => readImport(new Uint8Array(buffer), file), () => {
            $("impwarn0").textContent = "Couldn't load it here: a page opened from a file can't fetch others. Use " +
                "the page online, or choose " + file + " from the tracker's mods folder.";
            e.target.value = "";
        });
    };
    $("impnext").onclick = showInstrumentStep;
    $("impback").onclick = () => showImportStep("impchoose");
    $("impgo").onclick = doImport;
    $("impclose").onclick = () => $("importbox").close();
    $("importbox").addEventListener("close", () => { if (previewSrc) try { previewSrc.stop(); } catch (e) { /* done */ } });
    $("impok").onclick = () => $("importbox").close();
    // The examples in two groups: songs made of whole beats (they open in the Beat maker), and Tracker songs.
    const groups = [["Beat maker songs", []], ["Tracker songs", []]];
    EXAMPLES.forEach((ex, i) => groups[beatsMisfit(Song.readText(ex.text, ex.file)) ? 1 : 0][1].push(new Option(ex.title, i)));
    groups[0][1].sort((a, b) => (EXAMPLES[b.value].file === "first_beats.py") - (EXAMPLES[a.value].file === "first_beats.py"));   // the first song first
    groups.forEach(([label, options]) => {
        const g = document.createElement("optgroup");
        g.label = label;
        options.forEach(o => g.appendChild(o));
        $("examples").appendChild(g);
    });
    $("examples").onchange = e => {
        const ex = EXAMPLES[e.target.value];
        e.target.value = "";
        if (!ex) return;
        stopPlayback();
        change(() => { song = Song.readText(ex.text, ex.file); view.pos = 0; view.row = 0; view.inst = instNumbers()[0] || 1; });
        status("Opened " + ex.title + ". Undo brings back the song you had.");
        warnIfTracker();
        $("grid").focus();
    };
    $("file").onchange = e => {
        const file = e.target.files[0];
        if (!file) return;
        file.text().then(text => {
            try {
                const s = Song.readText(text, file.name);
                change(() => { song = s; view.pos = 0; view.row = 0; view.inst = instNumbers()[0] || 1; });
                status("Opened " + file.name + ".");
                warnIfTracker();
            } catch (err) {
                status("Couldn't open it: " + err.message, true);
            }
        });
        e.target.value = "";
    };
    $("savepy").onclick = () => {
        const result = check();
        if (result.error) return status("Fix this first: " + result.error, true);
        download(Song.writeText(song), fileName() + ".py", "text/plain");
    };
    $("savebin").onclick = () => {
        const result = check();
        if (result.error) return status("Fix this first: " + result.error, true);
        download(result.bin, "song.bin", "application/octet-stream");
        status("Saved song.bin: put it on the micro:bit with the player (main.py).");
    };
    $("saveplayer").onclick = () => {
        download(BOARD_PLAYER, "main.py", "text/plain");
        const screenFile = oledFile();
        if (screenFile) {
            download(screenFile, "oled.py", "text/plain");
            return status("Saved main.py (the player) and oled.py (the OLED screen). Put them on the micro:bit with song.bin.");
        }
        const lightsFile = stripFile();
        if (lightsFile) {
            download(lightsFile, "strip.py", "text/plain");
            return status("Saved main.py (the player) and strip.py (the LED strip). Put them on the micro:bit with song.bin.");
        }
        status("Saved main.py: the player. Put it on the micro:bit with song.bin.");
    };
    // The phone's note pad (under the pattern on a small screen): each button says what it does in data-pad.
    $("pad").addEventListener("click", e => {
        const b = e.target.closest("button");
        if (!b) return;
        const what = b.dataset.pad, n = pattern().length, insts = instNumbers();
        if (/^\d+$/.test(what)) typeNote(view.octave * 12 + Number(what) + 1);
        else if (what === "stop") typeStop();
        else if (what === "clear") clearField();
        else if (what === "up") advance(-1);
        else if (what === "down") advance(1);
        else if (what === "oct-") setOctave(view.octave - 1);
        else if (what === "oct+") setOctave(view.octave + 1);
        else if ((what === "inst-" || what === "inst+") && insts.length) {
            const at = insts.indexOf(view.inst), step = what === "inst+" ? 1 : -1;
            view.inst = insts[((at < 0 ? 0 : at + step) % insts.length + insts.length) % insts.length];
            renderInstruments();
            renderEditor();
        }
    });
    // The screen turning (or a window resized) between small and big: the cursor line's words change with it.
    matchMedia("(max-width: 900px)").addEventListener("change", describeCursor);
    // On a phone or a small tablet: one panel at a time, picked with the tabs at the bottom (style.css shows the
    // panel named by body's data-tab).
    document.querySelectorAll("#tabs button").forEach(b => {
        b.onclick = () => {
            document.body.dataset.tab = b.dataset.tab;
            document.querySelectorAll("#tabs button").forEach(o => o.classList.toggle("on", o === b));
            if (b.dataset.tab === "pattern") markCursor();
        };
    });
    $("oledfx").onchange = saveOled;
    $("oledflash").onchange = saveOled;
    $("oledtrack").onchange = saveOled;
    $("stripfx").onchange = saveStrip;
    $("stripleds").onchange = saveStrip;
    $("share").onclick = openShare;
    $("shareclose").onclick = () => $("sharebox").close();
    $("sharecopy").onclick = () => copyLink(shareLink, "Link copied: paste it into an email or message.");
    $("phoneplay").onclick = () => startPlayback("song");
    $("phonestop").onclick = () => stopPlayback();
    $("phonesend").onclick = sendLink;
    $("phonetracker").onclick = () => {
        stopPlayback();
        phoneDismissed = true;
        $("phone").hidden = true;
        document.body.classList.remove("phonemode");
        history.replaceState(null, "", location.pathname + location.search);
    };
    window.addEventListener("hashchange", openLink);   // a song link pasted into this tab's address
    $("send").onclick = sendToBoard;
    $("savehex").onclick = saveHex;

    $("playsong").onclick = () => startPlayback("song");
    $("playpattern").onclick = () => startPlayback("pattern");
    $("playhere").onclick = () => startPlayback("here");
    $("stop").onclick = () => stopPlayback();
    $("undo").onclick = undo;
    $("redo").onclick = redo;

    // The order list
    $("orderadd").onclick = () => change(() => { song.order.splice(view.pos + 1, 0, patNum()); view.pos++; });
    $("orderdel").onclick = () => {
        if (song.order.length < 2) return status("The order list needs at least one pattern.", true);
        change(() => {
            song.order.splice(view.pos, 1);
            if (song.restart >= song.order.length) song.restart = song.order.length - 1;
        });
    };
    $("orderdown").onclick = () => {
        const before = patNumbers().filter(n => n < patNum());
        if (before.length) change(() => { song.order[view.pos] = before[before.length - 1]; });
    };
    $("orderup").onclick = () => {
        const after = patNumbers().filter(n => n > patNum());
        if (after.length) return change(() => { song.order[view.pos] = after[0]; });
        const n = newNumber();
        if (n === null) return status("A song can have patterns 00 to 255: they're all used.", true);
        change(() => { song.patterns[n] = emptyPattern(pattern().length); song.order[view.pos] = n; });
    };
    $("patnew").onclick = () => insertPattern(emptyPattern(pattern().length));
    $("patcopy").onclick = () => insertPattern(clone(pattern()));
    $("rows").onchange = e => {
        const n = numberIn(e.target.value, 1, 256, 64);
        change(() => {
            const p = pattern();
            while (p.length > n) p.pop();
            while (p.length < n) p.push([null, null, null, null]);
        });
    };
    $("restart").onchange = e => change(() => {
        song.restart = numberIn(e.target.value, 0, song.order.length - 1, 0);
    });

    // The instruments
    $("instnew").onclick = () => addInstruments([{name: "new", wave: [0, 50], volume: null, pitch: null, duty: null}]);
    $("instcopy").onclick = () => { if (song.instruments[view.inst]) addInstruments([song.instruments[view.inst]]); };
    $("instdel").onclick = () => {
        let uses = 0;
        for (const p of Object.values(song.patterns)) for (const row of p) for (const c of row) if (c && c[1] === view.inst) uses++;
        if (uses) return status("Instrument " + two(view.inst) + " plays " + uses + " notes: change them to another instrument first.", true);
        change(() => { delete song.instruments[view.inst]; });
    };
    const inst = () => song.instruments[view.inst];
    $("instname").onchange = e => change(() => { inst().name = e.target.value.trim().replace(/\s+/g, "_") || "instrument"; });
    $("wave").onchange = e => change(() => {
        const w = Number(e.target.value), old = inst().wave;
        if (w === 0) inst().wave = [0, old[0] === 0 ? old[1] : 50];
        else if (w === Song.DRAWN) inst().wave = [Song.DRAWN, 8, 11, 13, 15, 15, 13, 11, 8, 7, 4, 2, 0, 0, 2, 4, 7];
        else inst().wave = [w];
        if (w !== 0) inst().duty = null;
    });
    $("dutyval").onchange = e => change(() => {
        inst().wave = [0, numberIn(e.target.value, 1, 99, 50)];
    });
    $("points").onchange = e => change(() => {
        const n = numberIn(e.target.value, 2, 32, 16);
        const old = inst().wave.slice(1);
        inst().wave = [Song.DRAWN].concat(Array.from({length: n}, (_, i) => old[Math.floor(i * old.length / n)]));
    });
    let drawing = false;
    const drawAt = e => {
        const cv = $("drawn"), box = cv.getBoundingClientRect();
        const points = inst().wave.length - 1;
        const i = Math.max(0, Math.min(points - 1, Math.floor((e.clientX - box.left) / box.width * points)));
        const v = Math.max(0, Math.min(15, 15 - Math.floor((e.clientY - box.top) / box.height * 16)));
        inst().wave[i + 1] = v;
        drawWaveCanvas();
    };
    $("drawn").addEventListener("mousedown", e => {
        undoStack.push(JSON.stringify(song));
        redoStack = [];
        drawing = true;
        drawAt(e);
    });
    $("drawn").addEventListener("mousemove", e => { if (drawing) drawAt(e); });
    window.addEventListener("mouseup", () => {
        if (drawing) {
            drawing = false;
            changed();
        }
    });
    for (const [name, low, high] of Song.ENVELOPES) {
        const input = $("env" + name);
        const parse = () => {
            const text = input.value.trim();
            if (text === "") return null;
            return Song.envelope(text.split(/\s+/), low, high, name);
        };
        input.oninput = () => {
            try {
                drawEnvelope(name, parse());
                input.classList.remove("wrong");
                describeCursor();
            } catch (err) {
                input.classList.add("wrong");
                status(name + ": " + err.message, true);
            }
        };
        input.onchange = () => {
            try {
                const env = parse();
                change(() => { inst()[name] = env; }, {editor: false});
            } catch (err) {
                status(name + ": " + err.message + " (not changed)", true);
            }
        };
    }
    $("sets").onchange = renderSets;
    $("setall").onclick = () => addInstruments(setInstruments(SETS[$("sets").value]));
    setUpBeats();
}

// A fresh start (for a club's shared laptops): index.html?fresh forgets everything this browser kept (the song,
// the mode, octave and step, the OLED screen and LED strip) and opens as a first visit does; ?fresh&mode=tracker
// opens the Tracker. Then "fresh" comes out of the address, so a reload keeps your work. Undo brings back the song
// the browser had.
const freshAsked = new URLSearchParams(location.search).has("fresh");
let freshOld = null;
if (freshAsked) {
    try {
        const kept = JSON.parse(localStorage.getItem(STORE));
        if (kept && kept.song) freshOld = JSON.stringify(kept.song);
        [STORE, MODE_STORE, OLED_STORE, STRIP_STORE].forEach(k => localStorage.removeItem(k));
    } catch (e) { /* nothing kept, or the browser keeps nothing: fresh anyway */ }
}
load();
setUp();
// A link can open an example: index.html?example=0 opens the first in the menu. Undo brings back the song you had.
const asked = EXAMPLES[new URLSearchParams(location.search).get("example")];
if (asked) {
    undoStack.push(JSON.stringify(song));
    song = Song.readText(asked.text, asked.file);
    view.pos = 0;
    view.row = 0;
    view.inst = instNumbers()[0] || 1;
    scheduleSave();
    setTimeout(() => status("Opened " + asked.title + ": press ▶ Song to hear it. Undo brings back the song you had."), 0);
}
clampView();
$("octave").value = view.octave;
$("step").value = view.step;
loadOled();
loadStrip();
setMode(firstMode());
renderAll();
renderSets();
renderMeter();
$("grid").focus();
if (freshAsked) {
    if (freshOld) undoStack.push(freshOld);
    const params = new URLSearchParams(location.search);
    params.delete("fresh");
    history.replaceState(null, "", location.pathname + (params.toString() ? "?" + params : "") + location.hash);
    status("A fresh start: everything as on a first visit." + (freshOld ? " Undo brings back the song this browser had." : ""));
}
openLink();
