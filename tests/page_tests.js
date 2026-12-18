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

// A fresh page: open it, clear what it keeps in the browser, open it again.
async function fresh(b, options) {
    await b.open(PAGE, options);
    await b.run("localStorage.clear()");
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
