// Techno:bit tracker: the Beat maker, a grid like MakeCode's melody editor.
//
// A pattern of 64 rows is 16 beats of 4 rows. Each track gets a grid: a column for each beat, a row for each of
// 8 notes (or 8 drums), and at most one note a beat, like MakeCode. The 4 tracks sound together, so a beat can
// have up to 4 notes. The grid is only another way of looking at the pattern: a click writes a real note in the
// real song, and the Tracker shows it. A track the grid can't show (notes between the beats, effects, notes off
// the scale) is left alone: it can be changed in the Tracker.
//
// Loaded before tracker.js; these functions use its song, view, change() and so on when they're called.

"use strict";

const MODE_STORE = "technobit-mode";
const ROWS_A_BEAT = 4, MOST_BEATS = 16;

// The scales: their 8 notes, bottom row to top. C pentatonic is C major without F and B, the two notes a semitone
// from a neighbour, so no two of its notes rub: whatever you click sounds fine together. A minor has C major's
// notes, from A (a sadder sound); A minor pentatonic has C pentatonic's notes, from A.
const SCALES = [
    {name: "C pentatonic", notes: ["C-4", "D-4", "E-4", "G-4", "A-4", "C-5", "D-5", "E-5"]},
    {name: "A minor pentatonic", notes: ["A-4", "C-5", "D-5", "E-5", "G-5", "A-5", "C-6", "D-6"]},
    {name: "C major", notes: ["C-4", "D-4", "E-4", "F-4", "G-4", "A-4", "B-4", "C-5"]},
    {name: "A minor", notes: ["A-4", "B-4", "C-5", "D-5", "E-5", "F-5", "G-5", "A-5"]},
];

// The tabs: one for each track, in the tracks' order. Each has a ready-made sound from a set of instruments
// (sets.js), added to the song the first time it's needed. The bass plays an octave below the scale.
const LANES = [
    {name: "Melody", track: 0, shift: 0, set: "Melody", sound: "lead", colour: "#ff8a65"},
    {name: "Bass", track: 1, shift: -12, set: "Bass", sound: "bass", colour: "#7fc8ff"},
    {name: "Harmony", track: 2, shift: 0, set: "Melody", sound: "piano", colour: "#8be08b"},
    {name: "Drums", track: 3, drums: true, colour: "#ffd54f"},
];

// The drum rows, bottom to top: the instrument (by name, from the basic drum kit) and the note it's played on.
const DRUMS = [
    {sound: "kick", note: "C-4", label: "kick"},
    {sound: "snare", note: "C-4", label: "snare"},
    {sound: "clap", note: "C-4", label: "clap"},
    {sound: "hat", note: "C-4", label: "hat"},
    {sound: "openhat", note: "C-4", label: "open hat"},
    {sound: "tom", note: "C-4", label: "low tom"},
    {sound: "tom", note: "G-4", label: "high tom"},
    {sound: "crash", note: "C-4", label: "crash"},
];
const DRUM_SET = "Drum kit: basic";

// The rows' colours, bottom to top: MakeCode's melody editor's, so it looks like what students know.
const ROW_COLOURS = ["#b4009e", "#5c2d91", "#0078d7", "#008272", "#107c10", "#ffb900", "#d83b01", "#a80000"];

const beats = {mode: "tracker", lane: 0, scale: 0};

// --- The mode: Tracker or Beat maker ---

// Which mode the page opens in: the link's ?mode=, or the last one used; a first visit opens the Beat maker.
function firstMode() {
    const asked = new URLSearchParams(location.search).get("mode");
    if (asked === "beats" || asked === "tracker") return asked;
    try { return localStorage.getItem(MODE_STORE) || "beats"; } catch (e) { return "beats"; }
}

function setMode(mode) {
    beats.mode = mode;
    document.body.dataset.mode = mode;
    // The extras (OLED screen, LED strip): under the grid in the Beat maker, in the left column in the Tracker.
    if (mode === "beats") $("beats").appendChild($("extras"));
    else $("left").appendChild($("extras"));
    if (mode === "beats" && document.body.dataset.tab === "extras") document.querySelector("#tabs [data-tab=pattern]").click();
    document.querySelectorAll("#modes button").forEach(b => b.classList.toggle("on", b.dataset.mode === mode));
    try { localStorage.setItem(MODE_STORE, mode); } catch (e) { /* not kept: fine */ }
    if (mode === "beats") { renderBeats(); describeCursor(); warnIfTracker(); }
    else markCursor();
}

// --- Reading and writing a track as beats ---

const STOP = Song.noteCode("===");
const scaleNotes = (lane, scale) => scale.notes.map(n => Song.noteCode(n) + (lane.shift || 0));
const plainCell = cell => cell[2] === null && !cell[3];   // no volume, no effect
const instByName = name => instNumbers().find(n => song.instruments[n].name === name);

// Can the grid show this pattern at all? null if it can, or why not.
function beatsProblem(p) {
    if (p.length % ROWS_A_BEAT || p.length > MOST_BEATS * ROWS_A_BEAT) {
        return "This pattern has " + p.length + " rows: the Beat maker shows whole beats of 4 rows, up to 16 beats " +
               "(64 rows). Change it in the Tracker.";
    }
    return null;
}

// A track of a pattern as beats: cells[beat] = the grid row of its note (0 at the bottom) or null, and the
// instrument its notes use. ok is false (with why) when the track has something the grid can't show. s: the song
// the pattern is in (its drums are found by their instruments' names), the song on the page if not given.
function readLane(p, lane, scale, s) {
    const problem = beatsProblem(p);
    if (problem) return {ok: false, why: problem, cells: []};
    const notes = lane.drums ? null : scaleNotes(lane, scale);
    const cells = [], gaps = [];
    let inst = null;
    const no = why => ({ok: false, why: lane.name + " " + why + ": change it in the Tracker.", cells: []});
    for (let r = 0; r < p.length; r++) {
        const cell = p[r][lane.track], onBeat = r % ROWS_A_BEAT === 0;
        if (Song.isEmptyCell(cell)) { if (onBeat) cells.push(null); continue; }
        // The gap before a repeated note (see writeLane): a === on a beat's last row. Checked below.
        if (!lane.drums && r % ROWS_A_BEAT === ROWS_A_BEAT - 1 && cell[0] === STOP && !cell[1] && plainCell(cell)) {
            gaps.push(Math.floor(r / ROWS_A_BEAT));
            continue;
        }
        if (!onBeat) return no("has notes between the beats");
        if (!plainCell(cell)) return no("has volumes or effects");
        if (cell[0] === STOP && !lane.drums) { cells.push(null); continue; }
        if (!cell[0] || !cell[1]) return no("has a cell the Beat maker can't show");
        let row;
        if (lane.drums) {
            const i = (s || song).instruments[cell[1]];
            row = DRUMS.findIndex(d => i && i.name === d.sound && Song.noteCode(d.note) === cell[0]);
            if (row < 0) return no("has drums the Beat maker doesn't have");
        } else {
            if (inst !== null && inst !== cell[1]) return no("uses more than one instrument here");
            inst = cell[1];
            row = notes.indexOf(cell[0]);
            if (row < 0) return no("has notes that aren't in the " + scale.name + " scale (try another scale)");
        }
        cells.push(row);
    }
    // A gap is the Beat maker's only where a note is followed by the same note.
    if (gaps.some(b => cells[b] === null || cells[b] !== cells[(b + 1) % cells.length])) return no("has notes between the beats");
    return {ok: true, cells, inst};
}

// Write a track's beats into a pattern: each note on its beat's first row, and a === on an empty beat after a
// note, so a note lasts one beat, as in MakeCode (drums stop by themselves). The same note on the next beat gets
// a === on this beat's last row: a moment's quiet between them, or the two would run together into one long note.
function writeLane(p, lane, scale, cells, inst) {
    const notes = lane.drums ? null : scaleNotes(lane, scale);
    const n = cells.length;
    for (let r = 0; r < p.length; r++) p[r][lane.track] = null;
    cells.forEach((row, b) => {
        const r = b * ROWS_A_BEAT;
        if (row !== null) {
            p[r][lane.track] = lane.drums ? [Song.noteCode(DRUMS[row].note), instByName(DRUMS[row].sound), null, null]
                                          : [notes[row], inst, null, null];
            if (!lane.drums && cells[(b + 1) % n] === row) p[r + ROWS_A_BEAT - 1][lane.track] = [STOP, 0, null, null];
        } else if (!lane.drums && cells[(b + n - 1) % n] !== null) {
            p[r][lane.track] = [STOP, 0, null, null];
        }
    });
}

// Does a whole song fit the Beat maker? null if every pattern it plays can be shown (each in a scale of its own),
// or why not (the first thing found).
function beatsMisfit(s) {
    for (const pn of new Set(s.order)) {
        const p = s.patterns[pn], problem = beatsProblem(p);
        if (problem) return "Pattern " + two(pn) + ": " + problem;
        if (SCALES.some(sc => LANES.every(l => readLane(p, l, sc, s).ok))) continue;
        // No scale fits all of it: say why, in the scale its tunes fit best (the first track that doesn't fit).
        const best = SCALES.map(sc => LANES.filter(l => readLane(p, l, sc, s).ok).length);
        const sc = SCALES[best.indexOf(Math.max(...best))];
        return "Pattern " + two(pn) + ": " + LANES.map(l => readLane(p, l, sc, s)).find(r => !r.ok).why;
    }
    return null;
}

// In the Beat maker with a song it can't show all of: say so, and offer the Tracker. (Not while "Show me" runs.)
function warnIfTracker() {
    if (beats.mode !== "beats" || window.tourBusy || $("beatswarn").open) return;
    const why = beatsMisfit(song);
    if (!why) return;
    $("beatswhy").textContent = why;
    $("beatswarn").showModal();
}

// The instrument a track's new notes use: the one its notes use most in the song, or the track's ready-made sound.
function laneInstrument(lane) {
    const count = {};
    Object.values(song.patterns).forEach(p => p.forEach(row => {
        const cell = row[lane.track];
        if (cell && cell[1] && cell[0] && cell[0] !== STOP) count[cell[1]] = (count[cell[1]] || 0) + 1;
    }));
    const most = Object.keys(count).sort((a, b) => count[b] - count[a])[0];
    return most ? Number(most) : instByName(lane.sound);
}

// The ready-made sounds a click needs that the song doesn't have yet: [{name, inst}], from the sets.
function soundsNeeded(lane, row) {
    const wanted = lane.drums ? [[DRUM_SET, DRUMS[row].sound]] : laneInstrument(lane) ? [] : [[lane.set, lane.sound]];
    return wanted.filter(([, name]) => !instByName(name)).map(([setName, name]) => ({
        name, inst: setInstruments(SETS.find(s => s.name === setName)).find(i => i.name === name)}));
}

// --- Clicking the grid ---

function tapBeat(beat, row) {
    const lane = LANES[beats.lane], scale = SCALES[beats.scale];
    const now = readLane(pattern(), lane, scale);
    if (!now.ok) return status(now.why, true);
    const cells = now.cells.slice();
    cells[beat] = cells[beat] === row ? null : row;
    const adding = cells[beat] === null ? [] : soundsNeeded(lane, row);
    const free = [];
    for (let n = 1; n <= 99 && free.length < adding.length; n++) if (!song.instruments[n]) free.push(n);
    if (free.length < adding.length) return status("A song can have instruments 01 to 99: there's no room for " +
                                                   adding.map(a => a.name).join(", ") + ".", true);
    change(() => {
        adding.forEach((a, i) => { song.instruments[free[i]] = clone(a.inst); });
        writeLane(pattern(), lane, scale, cells, lane.drums ? null : now.inst || laneInstrument(lane));
    });
    if (cells[beat] !== null) {
        const cell = pattern()[beat * ROWS_A_BEAT][lane.track];
        previewInstrument(song.instruments[cell[1]], cell[0]);
    }
    if (adding.length) status("Added " + adding.map(a => a.name).join(", ") + " to the song's instruments.");
}

// A new scale: every pattern's notes move to the same rows of the new scale (the same tune, in the new scale).
function setScale(n) {
    const from = SCALES[beats.scale], to = SCALES[n];
    if (from === to) return;
    const moved = [];
    Object.values(song.patterns).forEach(p => LANES.filter(l => !l.drums).forEach(lane => {
        const r = readLane(p, lane, from);
        if (r.ok && r.cells.some(c => c !== null)) moved.push([p, lane, r]);
    }));
    beats.scale = n;
    if (!moved.length) return renderBeats();
    change(() => moved.forEach(([p, lane, r]) => writeLane(p, lane, to, r.cells, r.inst)));
    status("The notes moved to the " + to.name + " scale. Undo brings back " + from.name + ".");
}

// --- Drawing it ---

function renderBeats() {
    if (beats.mode !== "beats") return;
    const p = pattern(), problem = beatsProblem(p);
    // If the pattern's notes don't fit the scale picked but fit another, show it in that one (a song opened, or
    // another pattern: each can have its own scale).
    if (!problem) {
        const fits = s => LANES.every(l => l.drums || readLane(p, l, SCALES[s]).ok);
        if (!fits(beats.scale)) {
            const s = SCALES.findIndex((_, i) => fits(i));
            if (s >= 0) beats.scale = s;
        }
    }

    markLanes();
    $("beatscale").value = beats.scale;
    $("beatscale").disabled = LANES[beats.lane].drums;
    const lane = LANES[beats.lane], scale = SCALES[beats.scale];
    const mine = readLane(p, lane, scale);
    const n = problem ? MOST_BEATS : p.length / ROWS_A_BEAT;
    // The other tracks' notes, faded: on a tune's tab, the other tune tracks (a drum's row would mean nothing
    // there); none on the drums' tab.
    const others = lane.drums ? [] : LANES.filter(l => l !== lane && !l.drums)
        .map(l => ({lane: l, read: readLane(p, l, scale)})).filter(o => o.read.ok);
    const g = $("beatgrid");
    // The columns: the labels, then the beats, with a thin empty column between bars (every 4 beats).
    const gap = b => b % 4 === 0 && b > 0;
    g.style.gridTemplateColumns = "auto" + Array.from({length: n}, (_, b) => (gap(b) ? " 2px" : "") + " minmax(0, 1fr)").join("");
    // Under each beat's number, who's playing: a mark for each other track, in its tab's colour, lit when it has
    // a note in that beat (read straight from the pattern, so a greyed-out track shows too).
    const rest = LANES.filter(l => l !== lane);
    const plays = (l, b) => p.slice(b * ROWS_A_BEAT, (b + 1) * ROWS_A_BEAT)
        .some(row => row[l.track] && row[l.track][0] && row[l.track][0] !== STOP);
    const html = ['<div class="bl"></div>'];
    for (let b = 0; b < n; b++) {
        if (gap(b)) html.push("<div></div>");
        const who = rest.map(l => '<i title="' + l.name + '"' + (plays(l, b) ? ' style="background:' + l.colour + '"' : "") +
                                  "></i>").join("");
        html.push('<div class="bn' + (b % 4 === 0 ? " bar" : "") + '" data-b="' + b + '">' + (b + 1) +
                  '<span class="who">' + who + "</span></div>");
    }
    const labels = lane.drums ? DRUMS.map(d => d.label)
                              : scaleNotes(lane, scale).map(c => Song.noteName(c).replace("-", ""));
    for (let row = 7; row >= 0; row--) {
        html.push('<div class="bl">' + labels[row] + "</div>");
        for (let b = 0; b < n; b++) {
            const on = mine.ok && mine.cells[b] === row;
            if (gap(b)) html.push("<div></div>");
            const dots = others.filter(o => o.read.cells[b] === row)
                .map(o => '<span class="dot" style="background:' + o.lane.colour + '"></span>').join("");
            html.push('<div class="bc' + (on ? " on" : "") + '" data-b="' + b +
                      '" data-r="' + row + '"' + (on ? ' style="background:' + ROW_COLOURS[row] + '"' : "") + ">" +
                      dots + "</div>");
        }
    }
    g.innerHTML = html.join("");
    g.classList.toggle("locked", !mine.ok);
    $("beatnote").textContent = mine.ok ? (lane.drums
        ? "Click a square to put a drum on that beat; click it again to take it off. One drum a beat on this track."
        : "Click a square to put that note on that beat; click it again to take it off. One note a beat on each " +
          "track: the dots are the other tracks' notes, playing at the same time.") : mine.why;
    $("beatnote").classList.toggle("bad", !mine.ok);
    // The song's order list, one button a place: this one lit, the same pattern elsewhere outlined (changing it
    // changes those too).
    $("beatorder").innerHTML = song.order.map((pn, pos) => '<button data-pos="' + pos + '" class="' +
        (pos === view.pos ? "on" : pn === song.order[view.pos] ? "same" : "") + '" title="' +
        (pos === view.pos ? "The pattern on the grid" : pn === song.order[view.pos]
            ? "The same pattern again: changing the grid changes it here too" : "Click to show it on the grid") +
        '">' + two(pn) + "</button>").join("");
    $("beatleft").disabled = view.pos === 0;
    $("beatright").disabled = view.pos === song.order.length - 1;
    $("beatremove").disabled = song.order.length < 2;
    // Add: new beats, a copy, or any pattern the song has (those not in the order list any more said so).
    const used = new Set(song.order);
    $("beatadd").innerHTML = '<option value="">+ Add after this…</option>' +
        '<option value="new">16 new beats (empty)</option><option value="copy">a copy of these beats</option>' +
        '<optgroup label="a pattern the song has">' + patNumbers().map(pn => '<option value="' + pn + '">pattern ' +
        two(pn) + (used.has(pn) ? "" : " (not in the song)") + "</option>").join("") + "</optgroup>";
}

// The column playing now lit (row: the pattern's row playing; -1: none), and the place in the song playing.
function markBeat(row, position) {
    if (beats.mode !== "beats") return;
    document.querySelectorAll("#beatorder button").forEach((el, pos) => el.classList.toggle("playing", pos === position));
    const g = $("beatgrid");
    g.querySelectorAll(".playing").forEach(el => el.classList.remove("playing"));
    if (row < 0) return;
    g.querySelectorAll('[data-b="' + Math.floor(row / ROWS_A_BEAT) + '"]').forEach(el => el.classList.add("playing"));
}

// The tabs: the one shown lit; M (mute) and S (solo) as the Tracker's, the same settings (tracker.js's mute and
// solo): a silent track's name crossed out.
function markLanes() {
    const silent = silentTracks();
    document.querySelectorAll("#beatlanes .lane").forEach((el, i) => {
        const v = LANES[i].track;
        el.querySelector(".tab").classList.toggle("on", i === beats.lane);
        el.querySelector(".tab").classList.toggle("silent", silent[v]);
        el.querySelector(".m").classList.toggle("muted", mute[v]);
        el.querySelector(".s").classList.toggle("solo", solo[v]);
    });
}

function setUpBeats() {
    LANES.forEach((lane, i) => {
        const el = document.createElement("span");
        el.className = "lane";
        el.style.setProperty("--lane", lane.colour);
        el.innerHTML = '<button class="tab">' + lane.name + '</button>' +
            '<button class="m" title="Mute: silence this track. Click again to hear it">M</button>' +
            '<button class="s" title="Solo: hear only this track (and any other on solo). Click again to hear them all">S</button>';
        const flip = list => () => { list[lane.track] = !list[lane.track]; renderTracks(); markLanes(); remix(); };
        el.querySelector(".tab").onclick = () => { beats.lane = i; renderBeats(); };
        el.querySelector(".m").onclick = flip(mute);
        el.querySelector(".s").onclick = flip(solo);
        $("beatlanes").appendChild(el);
    });
    SCALES.forEach((s, i) => $("beatscale").add(new Option(s.name, i)));
    $("beatscale").onchange = e => setScale(Number(e.target.value));
    $("beatgrid").onclick = e => {
        const c = e.target.closest(".bc");
        if (c) tapBeat(Number(c.dataset.b), Number(c.dataset.r));
    };
    $("beatorder").onclick = e => {
        const el = e.target.closest("button");
        if (el) { view.pos = Number(el.dataset.pos); view.row = 0; renderAll(); }
    };
    // The order: Play again and Remove are the Tracker's Repeat and Remove; Move swaps with the next place.
    $("beatrepeat").onclick = () => $("orderadd").onclick();
    $("beatremove").onclick = () => $("orderdel").onclick();
    const swap = by => {
        const to = view.pos + by;
        if (to < 0 || to >= song.order.length) return;
        change(() => { [song.order[view.pos], song.order[to]] = [song.order[to], song.order[view.pos]]; view.pos = to; });
    };
    $("beatleft").onclick = () => swap(-1);
    $("beatright").onclick = () => swap(1);
    $("beatadd").onchange = e => {
        const v = e.target.value;
        e.target.value = "";
        if (v === "new") insertPattern(emptyPattern(MOST_BEATS * ROWS_A_BEAT));
        else if (v === "copy") insertPattern(clone(pattern()));
        else if (v !== "") change(() => { song.order.splice(view.pos + 1, 0, Number(v)); view.pos++; view.row = 0; });
    };
    document.querySelectorAll("#modes button").forEach(b => { b.onclick = () => setMode(b.dataset.mode); });
    $("beatstotracker").onclick = () => { $("beatswarn").close(); setMode("tracker"); };
    $("beatsstay").onclick = () => $("beatswarn").close();
}
