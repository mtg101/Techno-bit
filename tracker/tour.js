// Techno:bit tracker: "Show me", a quick guide that makes a little song in front of you.
//
// It drives the real page: it presses the same keys and clicks the same buttons a person would, so what it
// shows always matches the tracker. Each step says what's happening, shows the key it presses, and lights up
// what it clicks. Pause, Next and Stop work as you'd expect; at the end you keep the new song or go back to yours.
// There are two guides: STEPS for the Tracker and BEAT_STEPS for the Beat maker; it runs the one for the mode
// you're in. Change the words or the songs there.

"use strict";

const Tour = (() => {
    let running = false, paused = false, skip = false, stopped = false;
    let saved = null;        // the song you had: {song, undo, redo, view}
    let lit = null;          // the element lit up just now

    // --- Little helpers the steps use ---

    function wait(ms) {
        // Wait, but not while paused; Next cuts it short; Stop ends the whole guide.
        return new Promise((resolve, reject) => {
            let left = ms;
            const tick = () => {
                if (stopped) return reject(new Error("stopped"));
                if (skip) { skip = false; return resolve(); }
                if (!paused) left -= 50;
                if (left <= 0) return resolve();
                setTimeout(tick, 50);
            };
            tick();
        });
    }

    function light(el) {
        if (lit) lit.classList.remove("tourlit");
        lit = el;
        if (el) {
            el.classList.add("tourlit");
            el.scrollIntoView({block: "nearest"});
        }
    }

    function showKey(text) {
        const k = $("tourkey");
        k.textContent = text || "";
        k.hidden = !text;
        k.classList.remove("pressed");
        void k.offsetWidth;      // start the "pressed" flash again
        if (text) k.classList.add("pressed");
    }

    // Press a key on the pattern, as if typed: label is what the key shows ("Z", "↓").
    async function press(label, key, code, times) {
        for (let i = 0; i < (times || 1); i++) {
            showKey(label);
            $("grid").focus();
            $("grid").dispatchEvent(new KeyboardEvent("keydown", {key, code, bubbles: true, cancelable: true}));
            await wait(650);
        }
        showKey("");
    }
    const note = (letter, times) => press(letter, letter.toLowerCase(), "Key" + letter, times);

    // Click a cell of the pattern: row r, track v (0-3), on its note.
    async function clickCell(r, v) {
        const el = $("grid").querySelector('[data-r="' + r + '"][data-v="' + v + '"][data-f="0"]');
        light(el.parentElement);
        showKey("click");
        await wait(900);
        el.dispatchEvent(new MouseEvent("mousedown", {bubbles: true}));
        window.dispatchEvent(new MouseEvent("mouseup"));
        $("grid").focus();
        showKey("");
        light(null);
        await wait(400);
    }

    // Click an instrument in the song's list (by its number).
    async function pickInstrument(n) {
        const li = [...$("instruments").children].find(li => li.textContent.startsWith(two(n)));
        light(li);
        showKey("click");
        await wait(1000);
        li.click();
        $("grid").focus();
        showKey("");
        await wait(500);
        light(null);
    }

    // Set a box (Step, Octave, Rows in this pattern) to a value, as if chosen.
    async function setBox(id, value) {
        const el = $(id);
        light(el.closest("label") || el);
        await wait(900);
        el.value = value;
        el.dispatchEvent(new Event("change"));
        $("grid").focus();
        await wait(700);
        light(null);
    }

    // Click a button (by its id).
    async function clickButton(id) {
        light($(id));
        showKey("click");
        await wait(1000);
        $(id).click();
        $("grid").focus();
        showKey("");
        await wait(600);
        light(null);
    }

    // Click a position in the order list.
    async function pickPosition(pos) {
        const li = $("order").children[pos];
        light(li);
        showKey("click");
        await wait(1000);
        li.click();
        showKey("");
        await wait(500);
        light(null);
    }

    // --- In the Beat maker ---

    // Click a square of the grid: beat b (0-15), row r (0 at the bottom).
    async function tap(b, r, quick) {
        const el = () => $("beatgrid").querySelector('.bc[data-b="' + b + '"][data-r="' + r + '"]');
        light(el());
        showKey("click");
        await wait(quick ? 350 : 800);
        el().click();
        showKey("");
        light(null);
        await wait(quick ? 150 : 300);
    }
    // Click squares on one row, beat after beat (beats: a list).
    async function taps(r, beatList) {
        for (const b of beatList) await tap(b, r, true);
    }
    // A tune: rows[beat] = the row to click, or null for an empty beat.
    async function tune(rows) {
        for (let b = 0; b < rows.length; b++) if (rows[b] !== null) await tap(b, rows[b], true);
    }
    // Click a track's tab (0 Melody, 1 Bass, 2 Harmony, 3 Drums), or its M or S.
    async function lane(i, which) {
        const el = $("beatlanes").querySelectorAll(which ? "." + which : ".tab")[i];
        light(el);
        showKey("click");
        await wait(1000);
        el.click();
        showKey("");
        await wait(400);
        light(null);
    }

    // Play this pattern (or, with song, the whole song) for a while, then stop.
    async function listen(ms, whole) {
        light($(whole ? "playsong" : "playpattern"));
        showKey(whole ? "click" : "Space");
        await wait(whole ? 1000 : 500);
        showKey("");
        startPlayback(whole ? "song" : "pattern");
        try {
            await wait(ms);
        } finally {
            stopPlayback();
            light(null);
        }
    }

    // --- The steps: what it says, then what it does ---

    const STEPS = [
        {say: "Let's make a song: a drum beat and a tune. Watch the keys it presses. (Pause stops it for a bit; " +
              "Next skips ahead.)",
         do: async () => {
             light($("new"));
             await wait(1500);
             change(() => { song = newSong(); view.pos = 0; view.row = 0; view.track = 0; view.field = 0; view.inst = 1; });
             light(null);
         }},
        {say: "<b>New</b> starts an empty song with 5 instruments (right): lead, bass, kick, snare and hat. " +
              "Our pattern will be 2 bars long: <b>Rows in this pattern</b> 32.",
         do: () => setBox("rows", 32)},
        {say: "The pattern is a grid. It plays from the top down, one row at a time; <b>4 rows make a beat</b>. " +
              "Each of the 4 <b>tracks</b> plays one sound at a time.",
         do: () => wait(3500)},
        {say: "Drums first. Click <b>Track 4</b>, row 00, and pick the <b>kick</b>.",
         do: async () => { await clickCell(0, 3); await pickInstrument(3); }},
        {say: "<b>Step</b> 8: after each note the cursor jumps 8 rows (2 beats) down.",
         do: async () => { await setBox("octave", 4); await setBox("step", 8); }},
        {say: "Press <b>Z</b> to put in a note: Z is C. Drums play on C. Four kicks, one every 2 beats.",
         do: () => note("Z", 4)},
        {say: "Listen: <b>Space</b> plays the pattern round and round (Space again stops it).",
         do: () => listen(2600)},
        {say: "Now the snare, in between the kicks: down 4 rows (<b>↓</b> 4 times), pick the <b>snare</b>, and Z 4 times.",
         do: async () => {
             await press("↓", "ArrowDown", "ArrowDown", 4);
             await pickInstrument(4);
             await note("Z", 4);
         }},
        {say: "Hats on <b>Track 3</b>, between every beat: click row 02, pick the <b>hat</b>, Step 4, and Z 8 times.",
         do: async () => {
             await clickCell(2, 2);
             await pickInstrument(5);
             await setBox("step", 4);
             await note("Z", 8);
         }},
        {say: "That's a drum beat. Listen.",
         do: () => listen(3800)},
        {say: "Now a tune on <b>Track 1</b>: click row 00 and pick the <b>lead</b>. The top row of letters plays an " +
              "octave higher: <b>Q W E</b> are C D E.",
         do: async () => { await clickCell(0, 0); await pickInstrument(1); }},
        {say: "<b>E W Q W E E E</b>: one note a beat.",
         do: async () => {
             for (const k of ["E", "W", "Q", "W", "E", "E", "E"]) await note(k);
         }},
        {say: "<b>1</b> puts in a stop (===): the tune goes quiet there.",
         do: () => press("1", "1", "Digit1")},
        {say: "All together now.",
         do: () => listen(5200)},
        {say: "A song is made of <b>patterns</b>. <b>Copy pattern</b> makes pattern 01, a copy of this one, to " +
              "change: the drums stay, and we'll give it a new tune.",
         do: () => clickButton("patcopy")},
        {say: "The next bit of the tune on Track 1, row 00: <b>W W W</b>, <b>1</b> (a stop), <b>E T T</b>.",
         do: async () => {
             await clickCell(0, 0);
             for (const k of ["W", "W", "W"]) await note(k);
             await press("1", "1", "Digit1");
             for (const k of ["E", "T", "T"]) await note(k);
         }},
        {say: "The <b>order list</b> (left) says which pattern plays when: position 00 plays pattern 00, then " +
              "position 01 plays pattern 01.",
         do: async () => { light($("order")); await wait(4000); light(null); }},
        {say: "Play the first one twice: click position 00, then <b>Repeat</b>. Now it's 00, 00, 01.",
         do: async () => { await pickPosition(0); await clickButton("orderadd"); await wait(1500); }},
        {say: "<b>▶ Song</b> plays the order list from the top: pattern 00, 00 again, then 01. Watch the grid " +
              "follow it.",
         do: () => listen(10200, true)},
        {say: "That's a song! Next you could put a bass on <b>Track 2</b>, make more patterns, or " +
              "<b>Send to micro:bit</b>. <b>? Help</b> explains the rest.",
         do: () => wait(400), last: true},
    ];

    // The Beat maker's guide: drums, a bass, a tune, solo, a new scale, a second pattern, the song.
    const BEAT_STEPS = [
        {say: "Let's make a song in the <b>Beat maker</b>: drums, a bass, then a tune. Watch what it clicks. " +
              "(Pause stops it for a bit; Next skips ahead.)",
         do: async () => {
             light($("new"));
             await wait(1500);
             change(() => { song = newSong(); view.pos = 0; view.row = 0; beats.scale = 0; beats.lane = 0; });
             light(null);
         }},
        {say: "The grid is one pattern: <b>16 beats</b>, left to right. Each <b>tab</b> is a track with its own " +
              "grid; the 4 tracks play together.",
         do: async () => { light($("beatgrid")); await wait(3500); light($("beatlanes")); await wait(2500); light(null); }},
        {say: "Drums first: the <b>Drums</b> tab. Each row is a drum. A <b>kick</b> on every 4th beat.",
         do: async () => { await lane(3); await taps(0, [0, 4, 8, 12]); }},
        {say: "A <b>snare</b> in between the kicks. One drum a beat on this track.",
         do: () => taps(1, [2, 6, 10, 14])},
        {say: "And a <b>hat</b> on the beats left over.",
         do: () => taps(3, [1, 3, 5, 7, 9, 11, 13, 15])},
        {say: "Listen: <b>▶ Pattern</b> plays it round and round.",
         do: () => listen(5000)},
        {say: "Now the <b>Bass</b> tab: low notes, one a beat. The marks under the beat numbers show where the drums " +
              "play.",
         do: async () => { await lane(1); await tune([0, null, 0, null, 4, null, 4, null, 3, null, 3, null, 2, null, 2, null]); }},
        {say: "The tune on the <b>Melody</b> tab. The dots are the bass notes, playing at the same time. In this " +
              "scale (<b>C pentatonic</b>) no two notes clash, whatever you click.",
         do: async () => { await lane(0); await tune([4, null, 5, null, 7, null, 5, 4, 3, null, null, null, 2, 3, 4, null]); }},
        {say: "All together now.",
         do: () => listen(6600)},
        {say: "<b>S</b> (solo) by a tab plays only that track: just the drums. Click it again for everything.",
         do: async () => { await lane(3, "s"); await listen(3200); await lane(3, "s"); }},
        {say: "Change the <b>Scale</b> to <b>A minor pentatonic</b>: your notes move to the same rows of the new " +
              "scale. The same tune, a sadder sound.",
         do: async () => { await setBox("beatscale", 1); await listen(6600); }},
        {say: "A song is a list of <b>patterns</b>. <b>+ Add after this…</b>, then <b>a copy of these beats</b>: " +
              "pattern 01, to change a little.",
         do: () => setBox("beatadd", "copy")},
        {say: "A new ending for the tune in pattern 01: click a note again to take it off, click a new one.",
         do: async () => { await tap(13, 3); await tap(14, 4); await tap(13, 1); await tap(14, 0); }},
        {say: "<b>The song</b> (at the top) is 00 then 01. <b>▶ Song</b> plays them in order.",
         do: async () => { light($("beatorder")); await wait(2500); light(null); await listen(13400, true); }},
        {say: "That's a song! Make more patterns, try another scale, or <b>Send to micro:bit</b>. Switch to the " +
              "<b>Tracker</b> (top) to see your beats as rows.",
         do: () => wait(400), last: true},
    ];

    // --- Running it ---

    function panel(on) {
        $("tour").hidden = !on;
        $("tourcover").hidden = !on;
        document.body.classList.toggle("touring", on);
    }

    async function start() {
        if (running) return;
        stopPlayback();
        const steps = beats.mode === "beats" ? BEAT_STEPS : STEPS;   // the guide for the mode you're in
        running = true; paused = false; skip = false; stopped = false;
        saved = {song: JSON.stringify(song), undo: undoStack.slice(), redo: redoStack.slice(), view: clone(view)};
        window.tourBusy = true;          // while the guide runs, the page doesn't keep its song in place of yours
        panel(true);
        $("tourend").hidden = true;
        $("tourrun").hidden = false;
        $("tourpause").textContent = "Pause";
        try {
            for (let i = 0; i < steps.length; i++) {
                $("tourcount").textContent = (i + 1) + " / " + steps.length;
                $("toursay").innerHTML = steps[i].say;
                await wait(steps[i].last ? 0 : 1800);
                await steps[i].do();
                await wait(500);
            }
            $("tourrun").hidden = true;
            $("tourend").hidden = false;     // keep it, or go back to yours
        } catch (e) {
            if (!stopped) throw e;
        }
    }

    function finish(keep) {
        stopPlayback();
        light(null);
        showKey("");
        running = false;
        window.tourBusy = false;
        panel(false);
        if (keep) {
            undoStack = saved.undo.concat([saved.song]);   // one Undo still brings yours back
            redoStack = [];
            changed();
            status("Here's the guide's song: change it, play it, make it yours. Undo brings back the song you had.");
        } else {
            song = JSON.parse(saved.song);
            undoStack = saved.undo;
            redoStack = saved.redo;
            Object.assign(view, saved.view);
            changed();
            status("Back to your song.");
        }
    }

    function setUp() {
        $("tourbtn").onclick = start;
        $("tourpause").onclick = () => {
            paused = !paused;
            $("tourpause").textContent = paused ? "Carry on" : "Pause";
        };
        $("tournext").onclick = () => { skip = true; };
        $("tourstop").onclick = () => { stopped = true; finish(false); };
        $("tourkeep").onclick = () => finish(true);
        $("tourback").onclick = () => finish(false);
        // While it runs, your own keys don't change the song: Space pauses, Esc stops.
        window.addEventListener("keydown", e => {
            if (!running || !e.isTrusted) return;
            e.preventDefault();
            e.stopImmediatePropagation();
            if (e.key === " " && !$("tourrun").hidden) $("tourpause").click();
            if (e.key === "Escape") { stopped = true; finish(false); }
        }, true);
    }

    return {setUp, start, STEPS, BEAT_STEPS};
})();

Tour.setUp();
