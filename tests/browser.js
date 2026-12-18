// Techno:bit tests: Chrome, headless and muted, driven from Node.js (nothing to install: Chrome's own debugging
// protocol, over a WebSocket). For tests/page_tests.js.
//
//   const browser = await Browser.start()        Chrome starts: no window, no sound, a throwaway profile
//   await browser.open(url, {width, height, phone})   a fresh page (phone: touch, as a phone)
//   await browser.run(code)                       runs JavaScript in the page (an async function body: "return x")
//   await browser.key(code, {ctrl, shift})        presses a key, as a person would (code: "KeyZ", "ArrowDown"...)
//   await browser.shot(path)                      saves a screenshot
//   browser.errors                                errors the page has had (thrown, or console.error)
//   await browser.stop()
//
// Chrome is looked for where it usually is (Windows, Linux, macOS); set CHROME to say where it is instead.
// "Are you sure?" boxes (confirm) are answered OK.

"use strict";

const {spawn} = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const sleep = ms => new Promise(r => setTimeout(r, ms));

function findChrome() {
    const places = [process.env.CHROME,
        "C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/usr/bin/chromium", "/usr/bin/chromium-browser",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"];
    const found = places.find(p => p && fs.existsSync(p));
    if (!found) throw new Error("Chrome isn't installed where it usually is: set CHROME to where chrome is");
    return found;
}

// Each key a test can press: what Chrome needs to know about it.
const KEYS = {ArrowUp: 38, ArrowDown: 40, ArrowLeft: 37, ArrowRight: 39, Delete: 46, Escape: 27, Tab: 9, Space: 32};

class Browser {
    static async start() {
        const b = new Browser();
        b.profile = fs.mkdtempSync(path.join(os.tmpdir(), "technobit-test-"));
        const flags = ["--headless=new", "--mute-audio", "--remote-debugging-port=0", "--user-data-dir=" + b.profile,
                       "--autoplay-policy=no-user-gesture-required", "--no-first-run", "--disable-gpu", "about:blank"];
        if (process.platform === "linux") flags.unshift("--no-sandbox");   // GitHub's machines need it
        b.chrome = spawn(findChrome(), flags, {stdio: "ignore"});
        // Chrome picks a free port and writes it in the profile: wait for it (up to a minute: the first Chrome on a
        // fresh GitHub machine took over 10 s).
        let quit = null;
        b.chrome.on("exit", code => { quit = code; });
        const portFile = path.join(b.profile, "DevToolsActivePort");
        let port = "";
        for (let i = 0; i < 600 && !port; i++) {
            if (quit !== null) throw new Error("Chrome quit as it started (exit code " + quit + ")");
            try { port = fs.readFileSync(portFile, "utf8").split("\n")[0].trim(); } catch (e) { /* not there yet */ }
            if (!port) await sleep(100);
        }
        if (!port) throw new Error("Chrome didn't start in a minute");
        let page;
        for (let i = 0; i < 50 && !page; i++) {
            try { page = (await (await fetch("http://127.0.0.1:" + port + "/json")).json()).find(t => t.type === "page"); }
            catch (e) { await sleep(100); }
        }
        b.ws = new WebSocket(page.webSocketDebuggerUrl);
        await new Promise((ok, fail) => { b.ws.onopen = ok; b.ws.onerror = fail; });
        b.id = 0;
        b.waiting = {};
        b.errors = [];
        b.ws.onmessage = m => {
            const d = JSON.parse(m.data);
            if (d.id && b.waiting[d.id]) { b.waiting[d.id](d); delete b.waiting[d.id]; }
            if (d.method === "Runtime.exceptionThrown") {
                const e = d.params.exceptionDetails;
                b.errors.push((e.exception && e.exception.description) || e.text);
            }
            if (d.method === "Runtime.consoleAPICalled" && d.params.type === "error") {
                b.errors.push("console.error: " + d.params.args.map(a => a.value || a.description).join(" "));
            }
            if (d.method === "Page.javascriptDialogOpening") b.send("Page.handleJavaScriptDialog", {accept: true});
        };
        await b.send("Runtime.enable");
        await b.send("Page.enable");
        return b;
    }

    send(method, params) {
        return new Promise(r => {
            const id = ++this.id;
            this.waiting[id] = r;
            this.ws.send(JSON.stringify({id, method, params: params || {}}));
        });
    }

    async open(url, options) {
        options = options || {};
        const phone = !!options.phone;
        await this.send("Emulation.setDeviceMetricsOverride", {width: options.width || 1400, height: options.height || 850,
                                                              deviceScaleFactor: 1, mobile: phone});
        await this.send("Emulation.setTouchEmulationEnabled", {enabled: phone, maxTouchPoints: phone ? 5 : 1});
        await this.send("Page.navigate", {url: "about:blank"});   // so the page always loads afresh (even if
        await sleep(100);                                           // only the part after # changes)
        await this.send("Page.navigate", {url});
        for (let i = 0; i < 100; i++) {   // until the page has loaded and run its scripts
            await sleep(100);
            if (await this.run("return document.readyState === 'complete' && typeof song !== 'undefined'")) break;
        }
        await sleep(200);
    }

    async run(code) {
        const r = await this.send("Runtime.evaluate", {expression: "(async () => {" + code + "\n})()",
                                                       awaitPromise: true, returnByValue: true});
        if (r.result && r.result.exceptionDetails) {
            const e = r.result.exceptionDetails;
            throw new Error("in the page: " + ((e.exception && e.exception.description) || e.text));
        }
        return r.result && r.result.result ? r.result.result.value : undefined;
    }

    async key(code, mods) {
        mods = mods || {};
        const modifiers = (mods.ctrl ? 2 : 0) | (mods.shift ? 8 : 0);
        const letter = /^Key[A-Z]$/.test(code) ? code[3].toLowerCase() : /^Digit\d$/.test(code) ? code[5] : null;
        const key = letter ? (mods.shift ? letter.toUpperCase() : letter) : code === "Space" ? " " : code;
        const keyCode = letter ? letter.toUpperCase().charCodeAt(0) : KEYS[code];
        const base = {code, key, modifiers, windowsVirtualKeyCode: keyCode, nativeVirtualKeyCode: keyCode};
        await this.send("Input.dispatchKeyEvent", Object.assign({type: letter && !mods.ctrl ? "keyDown" : "rawKeyDown",
                                                                 text: letter && !mods.ctrl ? key : undefined}, base));
        await this.send("Input.dispatchKeyEvent", Object.assign({type: "keyUp"}, base));
        await sleep(30);
    }

    async shot(file) {
        const r = await this.send("Page.captureScreenshot", {format: "png"});
        if (r.result) fs.writeFileSync(file, Buffer.from(r.result.data, "base64"));
    }

    async stop() {
        try { this.ws.close(); } catch (e) { /* closed already */ }
        this.chrome.kill();
        await sleep(500);
        try { fs.rmSync(this.profile, {recursive: true, force: true}); } catch (e) { /* Chrome may still hold it: the OS clears its temp */ }
    }
}

module.exports = {Browser, sleep};
