// Techno:bit tests: the tracker page (tracker/index.html), in Chrome with no window and no sound.
//
//   node tests/page_tests.js              every test
//   node tests/page_tests.js share hex    only tests whose name has one of these words
//   node tests/page_tests.js --skip tour  every test but these
//
// Each test starts from a fresh page with nothing kept (the page keeps your song in the browser: that's cleared
// first), does what a person would (presses the buttons and keys) where it can, and checks what happened. A test
// that fails saves a screenshot in tests/failures/ (git ignores that folder). Needs Chrome (see browser.js).
//
// Adding a test: add a line to TESTS: a name, what it checks, and an async function that throws to fail (check()
// below does it for you).

"use strict";

const fs = require("fs");
const path = require("path");
const {pathToFileURL} = require("url");
const {Browser, sleep} = require("./browser.js");

const PAGE = pathToFileURL(path.join(__dirname, "..", "tracker", "index.html")).href;
const FAILURES = path.join(__dirname, "failures");

function check(ok, what) {
    if (!ok) throw new Error(what);
}

// A fresh page: open it, clear what it keeps in the browser, open it again. In the Tracker, unless options.mode
// says "beats" (the Beat maker) or "first" (as a first visit opens it: the Beat maker).
async function fresh(b, options) {
    options = options || {};
    await b.open(PAGE, options);
    await b.run("localStorage.clear()" + (options.mode === "first" ? "" :
                `; localStorage.setItem("technobit-mode", "${options.mode || "tracker"}")`));
    await b.open(PAGE, options);
    b.errors.length = 0;
}

// Saving: the page's download() is swapped for one that keeps what would have been saved, in window.saved.
const CATCH_SAVES = `window.saved = []; download = (data, name) => saved.push({name, data}); return 1;`;

// The files inside a .hex, read back with the micro:bit Foundation's library (the one that put them in).
const FILES_IN_HEX = hex => `
    if (typeof MICROPYTHON_HEX === "undefined") await loadScript("lib/micropython_hex.js");
    const files = new MicrobitLib.MicropythonFsHex(MICROPYTHON_HEX);
    files.importFilesFromIntelHex(${hex});
    const out = {};
    for (const name of files.ls()) out[name] = name.endsWith(".bin") ? files.readBytes(name).length : files.read(name);
    return out;`;

const TESTS = [
    ["loads", "the page opens with no errors: the song, the Examples menu, the meter says it fits", async b => {
        await fresh(b);
        check(await b.run("return song.title") !== undefined, "no song");
        const examples = await b.run("return [EXAMPLES.length, $('examples').options.length]");
        check(examples[0] >= 11 && examples[1] === examples[0] + 1, "the Examples menu: " + examples);
        check(/fits/.test(await b.run("return $('meter').textContent")), "the meter doesn't say it fits");
    }],

    ["examples play", "each example opens from the Examples menu and plays", async b => {
        await fresh(b);
        const count = await b.run("return EXAMPLES.length");
        for (let n = 0; n < count; n++) {
            const title = await b.run(`
                const menu = $('examples'); menu.value = '${n}'; menu.dispatchEvent(new Event('change'));
                return song.title`);
            check(title === await b.run(`return EXAMPLES[${n}].title`), "example " + n + " didn't open: " + title);
            await b.run("$('playsong').click()");
            await sleep(250);
            const playing = await b.run("return play ? [play.total, play.rows.length] : null");
            check(playing && playing[0] > 0 && playing[1] > 0, title + " doesn't play");
            check(/fits/.test(await b.run("return $('meter').textContent")), title + ": the meter doesn't say it fits");
            await b.run("$('stop').click()");
            check(await b.run("return play === null"), title + " didn't stop");
        }
    }],

    ["keys", "typing in the pattern: notes, ===, an instrument, moving, Delete, undo and redo", async b => {
        await fresh(b);
        await b.run("$('new').click(); view.octave = 4; $('grid').focus()");
        const cell = (r, v) => b.run(`return JSON.stringify(pattern()[${r}][${v}])`);
        await b.key("KeyZ");                     // C-4 with the instrument picked, then down a row
        await b.key("KeyX");                     // D-4
        await b.key("KeyQ");                     // C-5 (the row above)
        await b.key("Digit1");                   // === (stop)
        check(await cell(0, 0) === "[49,1,null,null]", "Z: " + await cell(0, 0));
        check(await cell(1, 0) === "[51,1,null,null]", "X: " + await cell(1, 0));
        check(await cell(2, 0) === "[61,1,null,null]", "Q: " + await cell(2, 0));
        check(await cell(3, 0) === "[97,0,null,null]", "1: " + await cell(3, 0));
        await b.key("ArrowRight");               // to the instrument column (the cursor is on row 4 now)
        await b.key("ArrowUp");
        await b.key("ArrowUp");
        await b.key("Digit0"); await b.key("Digit2");   // instrument 02 on row 2
        check(await cell(2, 0) === "[61,2,null,null]", "typing 02: " + await cell(2, 0));
        await b.run("view.row = 0; view.field = 0; markCursor()");
        await b.key("Delete");
        check(await cell(0, 0) === "null", "Delete: " + await cell(0, 0));
        await b.key("KeyZ", {ctrl: true});       // undo
        check(await cell(0, 0) === "[49,1,null,null]", "undo: " + await cell(0, 0));
        await b.key("KeyY", {ctrl: true});       // redo
        check(await cell(0, 0) === "null", "redo: " + await cell(0, 0));
    }],

    ["number boxes", "each number box keeps to its range and shows the number it uses", async b => {
        await fresh(b);
        // For each box: what's typed, and what it should show then (0 is kept in range; nonsense gets the usual).
        const tries = {bpm: [["400", "255"], ["-4", "32"], ["0", "32"], ["abc", "125"]],
                       speed: [["99", "31"], ["0", "1"], ["7.6", "8"], ["", "6"]],
                       rows: [["999", "256"], ["0", "1"], ["16", "16"]],
                       stripleds: [["400", "30"], ["-4", "1"], ["0", "1"], ["abc", "30"]]};
        for (const [id, pairs] of Object.entries(tries)) {
            for (const [typed, shown] of pairs) {
                const got = await b.run(`const e = $('${id}'); e.value = '${typed}';
                                         e.dispatchEvent(new Event('change')); return e.value`);
                check(got === shown, id + ": typed " + typed + ", shows " + got + " (should be " + shown + ")");
            }
        }
    }],

    ["save and open", "Save song.py, then Open... it: the same song; Save song.bin is the compiled song", async b => {
        await fresh(b);
        await b.run("const menu = $('examples'); menu.value = '3'; menu.dispatchEvent(new Event('change'))");
        await b.run(CATCH_SAVES);
        await b.run("$('savepy').click(); $('savebin').click()");
        const saved = await b.run("return saved.map(s => s.name)");
        check(saved.length === 2 && saved[0].endsWith(".py") && saved[1] === "song.bin", "saved: " + saved);
        const binSame = await b.run(`const bin = saved[1].data;
            const want = Song.pack(song); return bin.length === want.length && bin.every((x, i) => x === want[i])`);
        check(binSame, "the saved song.bin isn't the song compiled");
        const before = await b.run("return Song.writeText(song)");
        await b.run("$('new').click()");
        check(await b.run("return Song.writeText(song)") !== before, "New didn't start a new song");
        await b.run(`const dt = new DataTransfer(); dt.items.add(new File([saved[0].data], saved[0].name));
                     $('file').files = dt.files; $('file').dispatchEvent(new Event('change'))`);
        await sleep(300);
        check(await b.run("return Song.writeText(song)") === before, "opening the saved song.py gave a different song");
    }],

    ["kept", "the song is kept in the browser: after a reload it's still there, change and all", async b => {
        await fresh(b);
        await b.run("$('grid').focus(); view.row = 5; view.track = 2; view.field = 0; markCursor()");
        await b.key("KeyC");
        const before = await b.run("return Song.writeText(song)");
        await sleep(1500);   // the page saves a moment after a change
        await b.open(PAGE);
        check(await b.run("return Song.writeText(song)") === before, "after a reload the song isn't the same");
    }],

    ["share", "Share...: the link opens the same song; a link cut short says so and keeps your song", async b => {
        await fresh(b);
        await b.run("const menu = $('examples'); menu.value = '1'; menu.dispatchEvent(new Event('change'))");
        await b.run("await openShare()");
        const link = await b.run("return shareLink");
        check(await b.run("return $('sharebox').open"), "the Share box didn't open");
        check(link && link.includes("#1"), "no link: " + link);
        const shared = await b.run("return Song.writeText(song)");
        await b.run("$('new').click()");
        await b.open(PAGE + link.slice(link.indexOf("#")));
        await sleep(500);
        check(await b.run("return Song.writeText(song)") === shared, "the link opened a different song");
        check(await b.run("return location.hash") === "", "the link is still in the address");
        const mine = await b.run("return Song.writeText(song)");
        await b.open(PAGE + link.slice(link.indexOf("#"), link.length - 40));
        await sleep(500);
        check(/Couldn't open/.test(await b.run("return $('status').textContent")), "a cut-short link doesn't say so");
        check(await b.run("return Song.writeText(song)") === mine, "a cut-short link changed the song");
    }],

    ["hex", "Download .hex: MicroPython with main.py and song.bin; oled.py or strip.py only when picked", async b => {
        await fresh(b);
        await b.run(CATCH_SAVES);
        const hexFiles = async () => {
            await b.run("saved.length = 0; await saveHex()");
            return b.run(FILES_IN_HEX("saved[0].data"));
        };
        let files = await hexFiles();
        check(Object.keys(files).sort().join() === "main.py,song.bin", "with no extras: " + Object.keys(files));
        check(files["main.py"] === await b.run("return BOARD_PLAYER"), "main.py isn't the board's player");
        check(files["song.bin"] === await b.run("return Song.pack(song).length"), "song.bin isn't the song");
        await b.run("$('oledfx').value = 'bars'; $('oledfx').dispatchEvent(new Event('change'))");
        files = await hexFiles();
        check(Object.keys(files).sort().join() === "main.py,oled.py,song.bin", "with the OLED: " + Object.keys(files));
        check(files["oled.py"] === await b.run("return BOARD_OLED.bars"), "oled.py isn't the bars copy");
        await b.run(`$('stripfx').value = 'tracks'; $('stripfx').dispatchEvent(new Event('change'));
                     $('stripleds').value = '12'; $('stripleds').dispatchEvent(new Event('change'))`);
        files = await hexFiles();
        check(Object.keys(files).sort().join() === "main.py,song.bin,strip.py", "with the strip: " + Object.keys(files));
        check(files["strip.py"].includes("LEDS=12"), "strip.py doesn't have the number of lights");
    }],

    ["extras", "the OLED screen and the LED strip, one at a time; the meter counts them; the pretend ones light", async b => {
        await fresh(b);
        const meter = () => b.run("return Number($('meter').textContent.match(/files (\\d+)%/)[1])");
        const plain = await meter();
        await b.run("$('oledfx').value = 'tracker'; $('oledfx').dispatchEvent(new Event('change'))");
        check(await meter() > plain, "the meter doesn't count the OLED's file");
        await b.run("$('stripfx').value = 'meter'; $('stripfx').dispatchEvent(new Event('change'))");
        check(await b.run("return $('oledfx').value") === "", "picking the strip didn't turn the OLED off");
        check(await meter() > plain, "the meter doesn't count the strip's file");
        await b.run("$('playsong').click()");
        await sleep(1500);
        check(await b.run("return [...$('strip').children].some(s => s.style.background)"), "the pretend strip didn't light");
        await b.run("$('stop').click()");
        await b.run("$('oledfx').value = 'bars'; $('oledfx').dispatchEvent(new Event('change'))");
        check(await b.run("return $('stripfx').value") === "", "picking the OLED didn't turn the strip off");
        await b.run("$('playsong').click()");
        await sleep(1500);
        check(await b.run("return Array.from($('oled').getContext('2d').getImageData(0, 16, 128, 48).data).some((x, i) => i % 4 < 3 && x)"),
              "the pretend screen drew nothing");
        await b.run("$('stop').click()");
    }],

    ["phone", "on a phone: the tabs, the same top on each, the 4 tracks fit, the note pad puts notes in", async b => {
        await fresh(b, {width: 390, height: 844, phone: true});
        check(await b.run("return document.documentElement.scrollWidth") <= 390, "the page is wider than the phone");
        const shown = id => b.run(`return getComputedStyle($('${id}')).display !== 'none'`);
        for (const [tab, id] of [["song", "left"], ["inst", "right"], ["extras", "left"], ["pattern", "centre"]]) {
            await b.run(`document.querySelector('#tabs [data-tab=${tab}]').click()`);
            check(await shown(id), "the " + tab + " tab doesn't show #" + id);
            check(await shown("transport") && await shown("where"), "the " + tab + " tab has lost the top rows");
        }
        check(await b.run("return $('grid').children[0].scrollWidth <= $('grid').clientWidth"), "the 4 tracks don't fit");
        await b.run("$('new').click(); view.octave = 4; view.row = 0; view.track = 1; markCursor()");
        const pad = what => b.run(`document.querySelector('#pad [data-pad="${what}"]').click()`);
        await pad("0"); await pad("4"); await pad("oct+"); await pad("7"); await pad("stop");
        const cells = await b.run("return [0, 1, 2, 3].map(r => JSON.stringify(pattern()[r][1])).join(' ')");
        check(cells === "[49,1,null,null] [53,1,null,null] [68,1,null,null] [97,0,null,null]", "the note pad put in: " + cells);
        await pad("up"); await pad("clear");
        check(await b.run("return pattern()[3][1]") === null, "Clear didn't clear");
        // The Beat maker on a phone: the grid on the Pattern tab, fitting; the Song tab still has Send to micro:bit.
        await b.run("document.querySelector('#modes [data-mode=beats]').click()");
        check(await b.run("return $('beats').checkVisibility() && !$('grid').checkVisibility() && !$('pad').checkVisibility()"),
              "the Beat maker doesn't replace the pattern");
        check(await b.run("return document.documentElement.scrollWidth") <= 390 &&
              await b.run("return $('beatgrid').scrollWidth <= $('beatgrid').clientWidth"), "the Beat maker's grid doesn't fit");
        check(await b.run("return !document.querySelector('#tabs [data-tab=extras]').checkVisibility() && $('stripfx').checkVisibility()"),
              "on a phone the Beat maker still has an Extras tab, or no strip setting under the grid");
        await b.run("document.querySelector('#tabs [data-tab=song]').click()");
        const seen = id => b.run(`return $('${id}').checkVisibility()`);   // on the screen, its panel too
        check(await seen("send") && !(await seen("beats")), "the Song tab, in the Beat maker");
    }],

    ["beat maker", "the Beat maker: a first visit opens it; clicks write notes, drums and === in the real pattern; " +
     "a track it can't show is left alone; a new scale moves the notes; the switch is kept", async b => {
        await fresh(b, {mode: "first"});
        check(await b.run("return beats.mode") === "beats", "a first visit doesn't open the Beat maker");
        check(await b.run("return song.title") === "First beats", "a first visit doesn't open First beats");
        check(await b.run("return $('beatgrid').querySelectorAll('.bc.on').length") === 11,
              "First beats' melody isn't on the grid");
        // Who's playing, under each beat's number: on the Drums tab, beat 1 has the melody and the bass, beat 4 only
        // the bass... (First beats' first pattern).
        await b.run("$('beatlanes').querySelectorAll('.tab')[3].click()");
        const who = beat => b.run(`return [...$('beatgrid').querySelector('.bn[data-b="${beat}"]').querySelectorAll('i')]` +
                                  ".map(i => i.style.background ? i.title : '').join(',')");
        check(await who(0) === "Melody,Bass," && await who(3) === ",,", "who's playing on the Drums tab: " + await who(0) + " / " + await who(3));
        await b.run("$('beatlanes').querySelectorAll('.tab')[0].click()");
        check(await who(0) === "Bass,,Drums", "who's playing on the Melody tab: " + await who(0));
        // A new song: click notes on the Melody grid (row 0 = C4 in C pentatonic, beat 0 = row 0 of the pattern).
        await b.run("$('new').click()");
        const tap = (beat, row) => b.run(`$('beatgrid').querySelector('.bc[data-b="${beat}"][data-r="${row}"]').click()`);
        const cell = (r, track) => b.run(`return JSON.stringify(pattern()[${r}][${track}])`);
        await tap(0, 0); await tap(1, 2); await tap(3, 7);
        const lead = await b.run("return instByName('lead')");
        check(await cell(0, 0) === `[49,${lead},null,null]`, "beat 1, C4: " + await cell(0, 0));
        check(await cell(4, 0) === `[53,${lead},null,null]`, "beat 2, E4: " + await cell(4, 0));
        check(await cell(8, 0) === "[97,0,null,null]", "beat 3 (empty after a note) has no ===: " + await cell(8, 0));
        check(await cell(12, 0) === `[65,${lead},null,null]`, "beat 4, E5: " + await cell(12, 0));
        check(await cell(16, 0) === "[97,0,null,null]", "beat 5 has no ===: " + await cell(16, 0));
        check(await cell(20, 0) === "null" && await cell(2, 0) === "null", "a cell that should be empty isn't");
        await tap(1, 4);   // another note on beat 2: it takes the place of E4
        check(await cell(4, 0) === `[58,${lead},null,null]`, "a second note on a beat: " + await cell(4, 0));
        await tap(1, 4);   // clicked again: gone
        check(await cell(4, 0) === "[97,0,null,null]", "clicking a note again didn't take it off: " + await cell(4, 0));
        await b.key("KeyZ", {ctrl: true});
        check(await cell(4, 0) === `[58,${lead},null,null]`, "Undo didn't bring the note back");
        // The same note twice in a row: a === on the first beat's last row, so they don't run together; the grid
        // still reads it; taking the second away takes the gap away.
        await tap(6, 3); await tap(7, 3);
        check(await cell(24, 0) === `[56,${lead},null,null]` && await cell(27, 0) === "[97,0,null,null]" &&
              await cell(28, 0) === `[56,${lead},null,null]` && await cell(31, 0) === "null",
              "a repeated note's gap: " + [24, 27, 28, 31].map(r => r).join());
        check(await b.run("return readLane(pattern(), LANES[0], SCALES[beats.scale]).ok"), "the grid can't read the gap");
        await tap(7, 3);
        check(await cell(27, 0) === "null", "the gap stayed after the repeat went");
        await tap(6, 3);
        // Bass: an octave lower; the melody's notes show as dots.
        await b.run("$('beatlanes').querySelectorAll('.tab')[1].click()");
        await tap(0, 0);
        check(await cell(0, 1) === `[37,${await b.run("return instByName('bass')")},null,null]`, "bass C3: " + await cell(0, 1));
        check(await b.run("return $('beatgrid').querySelectorAll('.dot').length") === 3, "the melody's dots don't show on Bass");
        // Drums: clap isn't in a new song: the first click adds it; one drum a beat.
        await b.run("$('beatlanes').querySelectorAll('.tab')[3].click()");
        check(await b.run("return instByName('clap')") === undefined, "a new song already has a clap");
        await tap(2, 2);
        const clap = await b.run("return instByName('clap')");
        check(clap && await cell(8, 3) === `[49,${clap},null,null]`, "the clap: " + await cell(8, 3));
        await tap(2, 6);
        check(await cell(8, 3) === `[56,${await b.run("return instByName('tom')")},null,null]`, "the high tom (G-4): " + await cell(8, 3));
        check(await cell(12, 3) === "null", "drums got a ===");
        // A new scale: the notes move to the same rows (C4 -> A4, E5 -> D6 in A minor pentatonic).
        await b.run("$('beatlanes').querySelectorAll('.tab')[0].click(); $('beatscale').value = 1; $('beatscale').dispatchEvent(new Event('change'))");
        check(await cell(0, 0) === `[58,${lead},null,null]` && await cell(12, 0) === `[75,${lead},null,null]`,
              "A minor pentatonic: " + await cell(0, 0) + " " + await cell(12, 0));
        // A track with a note between the beats: shown as locked, and a click changes nothing.
        await b.run("pattern()[2][0] = [61, " + lead + ", null, null]; renderAll()");
        check(await b.run("return $('beatgrid').classList.contains('locked') && /between the beats/.test($('beatnote').textContent)"),
              "a note between the beats doesn't lock the grid");
        const before = await b.run("return JSON.stringify(pattern())");
        await tap(5, 5);
        check(await b.run("return JSON.stringify(pattern())") === before, "a click on a locked track changed it");
        // + 16 more beats: a new empty 64-row pattern, next in the song.
        const add = what => b.run(`$('beatadd').value = '${what}'; $('beatadd').dispatchEvent(new Event('change'))`);
        await add("new");
        check(await b.run("return view.pos === 1 && song.order.length === 2 && pattern().length === 64 && " +
                          "pattern().every(r => r.every(c => c === null))"), "+ 16 more beats didn't add an empty pattern");
        // The song strip: a button a place in the order list, this one lit; a click goes there; the same pattern
        // elsewhere is marked.
        const strip = () => b.run("return [...$('beatorder').children].map(e => e.textContent + (e.className ? ':' + e.className : '')).join(' ')");
        check(await strip() === "00 01:on", "the song strip: " + await strip());
        await b.run("$('beatorder').children[0].click()");
        check(await b.run("return view.pos") === 0 && await strip() === "00:on 01", "clicking the song strip: " + await strip());
        await add("copy");
        await b.run("$('beatorder').children[1].click(); song.order.push(song.order[0]); renderAll()");
        check(await strip() === "00 02:on 01 00", "after Copy these beats: " + await strip());
        await b.run("$('beatorder').children[0].click()");
        check(await strip() === "00:on 02 01 00:same", "the same pattern again isn't marked: " + await strip());
        // Changing the order: Move, Play again, Remove (on the lit place).
        await b.run("$('beatright').click()");
        check(await strip() === "02 00:on 01 00:same", "Move ▶: " + await strip());
        await b.run("$('beatleft').click()");
        check(await strip() === "00:on 02 01 00:same", "◀ Move: " + await strip());
        check(await b.run("return $('beatleft').disabled"), "◀ Move isn't off at the start");
        await b.run("$('beatrepeat').click()");
        check(await strip() === "00:same 00:on 02 01 00:same", "Play again: " + await strip());
        await b.run("$('beatremove').click(); $('beatremove').click()");
        check(await strip() === "00 01:on 00", "Remove: " + await strip());
        // Pattern 02 isn't in the song now: Add can put it back (after the lit place), and says it's not in the song.
        check(await b.run("return [...$('beatadd').options].map(o => o.textContent).includes('pattern 02 (not in the song)')"),
              "Add doesn't offer pattern 02 as not in the song");
        await add("2");
        check(await strip() === "00 01 02:on 00", "Add pattern 02: " + await strip());
        await b.run("$('beatorder').children[0].click()");
        // Playing lights the beat's column.
        await b.run("$('playpattern').click()");
        await sleep(1000);
        check(await b.run("return $('beatgrid').querySelectorAll('.bc.playing').length") === 8, "no column lit while playing");
        await b.run("$('stop').click()");
        // Mute and solo: the same as the Tracker's (the tracks the player leaves silent), shown in both modes.
        await b.run("$('beatlanes').querySelectorAll('.s')[3].click()");
        check(await b.run("return JSON.stringify(silentTracks())") === "[true,true,true,false]", "Drums' S didn't solo the drums");
        check(await b.run("return $('tracks').querySelectorAll('button.solo').length") === 1, "the Tracker's S doesn't show the solo");
        await b.run("$('beatlanes').querySelectorAll('.s')[3].click(); $('beatlanes').querySelectorAll('.m')[1].click()");
        check(await b.run("return JSON.stringify(silentTracks())") === "[false,true,false,false]", "Bass's M didn't mute the bass");
        await b.run("$('tracks').querySelectorAll('button')[2].click()");   // the Tracker's M on track 2: on again
        check(await b.run("return !$('beatlanes').querySelectorAll('.m')[1].classList.contains('muted')"),
              "the Tracker's M doesn't show in the Beat maker");
        // The extras (the OLED screen and the LED strip) are there in the Beat maker too, and light as it plays.
        check(await b.run("return $('oledfx').checkVisibility() && $('stripfx').checkVisibility() && $('extras').parentElement.id === 'beats'"),
              "the Beat maker doesn't show the OLED and strip settings under the grid");
        await b.run("$('stripfx').value = 'meter'; $('stripfx').dispatchEvent(new Event('change')); $('playpattern').click()");
        await sleep(1200);
        check(await b.run("return [...$('strip').children].some(s => s.style.background)"), "the pretend strip didn't light in the Beat maker");
        await b.run("$('stop').click(); $('stripfx').value = ''; $('stripfx').dispatchEvent(new Event('change'))");
        // The switch: Tracker, kept after a reload; ?mode=beats opens the Beat maker anyway.
        await b.run("document.querySelector('#modes [data-mode=tracker]').click()");
        check(await b.run("return getComputedStyle($('grid')).display !== 'none' && getComputedStyle($('beats')).display === 'none'"),
              "Tracker doesn't show the pattern");
        check(await b.run("return $('extras').parentElement.id === 'left' && $('oledfx').checkVisibility()"),
              "the Tracker doesn't have the OLED and strip settings back on the left");
        await b.open(PAGE);
        check(await b.run("return beats.mode") === "tracker", "the Tracker wasn't kept after a reload");
        await b.open(PAGE + "?mode=beats");
        check(await b.run("return beats.mode") === "beats", "?mode=beats doesn't open the Beat maker");
    }],

    ["beats warning", "the Examples menu in two groups (Beat maker songs, Tracker songs); a song the Beat maker can't " +
     "show all of says so: switching to it, picking an example, opening the page in it", async b => {
        await fresh(b);   // the Tracker, with Korobeiniki
        const groups = await b.run("return [...$('examples').querySelectorAll('optgroup')].map(g => g.label + ': ' + " +
                                   "[...g.children].map(o => o.textContent).join(', '))");
        check(groups.length === 2 && groups[0] === "Beat maker songs: First beats, Au Clair de la Lune, London Bridge, Mary Had a Little Lamb, " +
                                    "Night Drive, Robot Dance, Sad Robot, Twinkle Twinkle Little Star" &&
              groups[1].startsWith("Tracker songs: Korobeiniki, Canon"), "the Examples menu: " + groups.join(" / "));
        const warned = () => b.run("return $('beatswarn').open");
        const pick = title => b.run(`const o = [...$('examples').options].find(o => o.textContent === ${JSON.stringify(title)});` +
                                    "$('examples').value = o.value; $('examples').dispatchEvent(new Event('change'))");
        check(!(await warned()), "a warning in the Tracker");
        await b.run("document.querySelector('#modes [data-mode=beats]').click()");
        check(await warned() && /^Pattern \d\d: /.test(await b.run("return $('beatswhy').textContent")),
              "switching to the Beat maker with Korobeiniki gives no warning (or no why)");
        await b.run("$('beatsstay').click()");
        check(!(await warned()) && await b.run("return beats.mode") === "beats", "Stay in the Beat maker");
        // Each Beat maker song: no warning, and on the grid in its own scale (no track greyed out).
        for (const [title, scale] of [["Robot Dance", "C major"], ["Night Drive", "A minor pentatonic"],
                                      ["Sad Robot", "A minor"], ["First beats", "C pentatonic"]]) {
            await pick(title);
            check(!(await warned()) && await b.run("return song.title") === title, title + " warns");
            const shows = await b.run("return SCALES[beats.scale].name + (LANES.every(l => readLane(pattern(), l, SCALES[beats.scale]).ok) ? '' : ': greyed')");
            check(shows === scale, title + " shows in " + shows);
        }
        await pick("Robot Dance");
        await pick("Canon");
        check(await warned(), "Canon in the Beat maker gives no warning");
        await b.run("$('beatstotracker').click()");
        check(!(await warned()) && await b.run("return beats.mode") === "tracker", "Open it in the Tracker");
        await sleep(700);   // the page keeps Canon in the browser
        await b.open(PAGE + "?mode=beats");
        check(await warned(), "opening the page in the Beat maker with Canon kept gives no warning");
        b.errors.length = 0;
    }],

    ["fresh", "?fresh forgets what the browser kept (song, mode, settings) and opens as a first visit; then a reload " +
     "keeps your work; Undo brings back the old song; ?fresh&mode=tracker opens the Tracker", async b => {
        await fresh(b);   // the Tracker, Korobeiniki: now make it "weird"
        await b.run("$('examples').value = 1; $('examples').dispatchEvent(new Event('change'));" +
                    "$('stripfx').value = 'rainbow'; $('stripfx').dispatchEvent(new Event('change')); setOctave(6)");
        const weird = await b.run("return Song.writeText(song)");
        await sleep(700);   // kept in the browser
        await b.open(PAGE + "?fresh");
        check(await b.run("return [beats.mode, song.title, $('stripfx').value, view.octave].join()") === "beats,First beats,,4",
              "?fresh didn't open as a first visit: " + await b.run("return [beats.mode, song.title, $('stripfx').value, view.octave].join()"));
        check(await b.run("return location.search") === "", "fresh is still in the address: " + await b.run("return location.search"));
        await b.run("$('beatgrid').querySelector('.bc[data-b=\"3\"][data-r=\"7\"]').click()");   // some work
        const mine = await b.run("return Song.writeText(song)");
        await sleep(700);
        await b.open(await b.run("return location.href"));
        check(await b.run("return Song.writeText(song)") === mine, "a reload after ?fresh lost the work");
        await b.open(PAGE + "?fresh");
        await b.key("KeyZ", {ctrl: true});
        check(await b.run("return Song.writeText(song)") === mine, "Undo after ?fresh doesn't bring back the old song");
        await b.open(PAGE + "?fresh&mode=tracker");
        check(await b.run("return [beats.mode, song.title, location.search].join()") === "tracker,Korobeiniki,?mode=tracker",
              "?fresh&mode=tracker: " + await b.run("return [beats.mode, song.title, location.search].join()"));
        check(weird !== mine, "the test's songs are the same");
    }],

    ["beat tour", "Show me in the Beat maker runs to the end: it makes its song in the grid (drums, bass, tune, a new " +
     "scale, a second pattern), leaves nothing on solo, and your song comes back after", async b => {
        await fresh(b, {mode: "beats"});
        const mine = await b.run("return Song.writeText(song)");
        await b.run("$('tourbtn').click()");
        check(await b.run("return $('tourcount').textContent.endsWith('/ ' + Tour.BEAT_STEPS.length)"),
              "Show me in the Beat maker didn't start the Beat maker's guide");
        const start = Date.now();
        while (Date.now() - start < 240000 && await b.run("return $('tourend').hidden")) await sleep(1000);
        check(!(await b.run("return $('tourend').hidden")), "the guide didn't reach the end in 4 minutes");
        check(await b.run("return beats.mode") === "beats", "the guide left the Beat maker");
        const made = await b.run(`const s = SCALES[beats.scale], read = n => LANES.map(l => readLane(song.patterns[n], l, s));
            return JSON.stringify({scale: s.name, order: song.order, ok: [0, 1].every(n => read(n).every(r => r.ok)),
                                   drums: read(0)[3].cells, tune0: read(0)[0].cells.slice(12), tune1: read(1)[0].cells.slice(12),
                                   silent: silentTracks()})`);
        check(made === JSON.stringify({scale: "A minor pentatonic", order: [0, 1], ok: true,
                                       drums: [0, 3, 1, 3, 0, 3, 1, 3, 0, 3, 1, 3, 0, 3, 1, 3],
                                       tune0: [2, 3, 4, null], tune1: [2, 1, 0, null], silent: [false, false, false, false]}),
              "the guide's song: " + made);
        await b.run("$('tourback').click()");
        await sleep(300);
        check(await b.run("return Song.writeText(song)") === mine, "your song didn't come back after the guide");
    }],

    ["tour", "Show me runs to the end, and your song comes back after", async b => {
        await fresh(b);
        const mine = await b.run("return Song.writeText(song)");
        await b.run("$('tourbtn').click()");
        const start = Date.now();
        while (Date.now() - start < 240000 && await b.run("return $('tourend').hidden")) await sleep(1000);
        check(!(await b.run("return $('tourend').hidden")), "the tour didn't reach the end in 4 minutes");
        check(await b.run("return song.patterns[1] !== undefined"), "the tour's song has no second pattern");
        await b.run("$('tourback').click()");
        await sleep(300);
        check(await b.run("return Song.writeText(song)") === mine, "your song didn't come back after the tour");
    }],
];

async function main() {
    const args = process.argv.slice(2);
    const skipAt = args.indexOf("--skip");
    const skip = skipAt >= 0 ? args.slice(skipAt + 1) : [];
    const words = skipAt >= 0 ? args.slice(0, skipAt) : args;
    const chosen = TESTS.filter(([name]) => (!words.length || words.some(w => name.includes(w))) &&
                                            !skip.some(w => name.includes(w)));
    const b = await Browser.start();
    let failed = 0;
    for (const [name, about, test] of chosen) {
        const start = Date.now();
        let problem = null;
        try {
            await test(b);
            if (b.errors.length) problem = "the page had errors: " + b.errors.join(" | ");
        } catch (e) {
            problem = e.message;
        }
        const seconds = ((Date.now() - start) / 1000).toFixed(0);
        console.log((problem ? "FAIL" : "PASS") + " " + seconds.padStart(4) + " s   " + name.padEnd(14) + about);
        if (problem) {
            failed++;
            console.log("        " + problem);
            fs.mkdirSync(FAILURES, {recursive: true});
            const shot = path.join(FAILURES, name.replace(/ /g, "_") + ".png");
            await b.shot(shot);
            console.log("        screenshot: " + path.relative(path.join(__dirname, ".."), shot));
        }
    }
    await b.stop();
    console.log(failed ? failed + " of " + chosen.length + " page tests failed." : "All " + chosen.length + " page tests passed.");
    process.exit(failed ? 1 : 0);
}

main().catch(e => { console.error(e); process.exit(1); });
