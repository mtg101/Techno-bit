// Techno:bit tracker: a song in a link, for Share.
//
// The whole song goes inside the link, after the "#": nothing is uploaded or kept anywhere, so anyone who has the
// link has the song, and nobody else does. The page shows the link as a QR code; a phone's camera reads it, and
// the link can then go home (by email or a message) to open on a computer.
//
// To keep the QR code small enough for a phone to read easily, the song is packed:
//   1. Its text (as Save song.py writes it), but each pattern written a track at a time, without the row numbers:
//      a track's cells look alike, so the next step finds lots of repeats.
//   2. Squeezed with deflate (the browser's own CompressionStream: the same squeezing as .zip files).
//   3. Written with 43 characters, 0-9 A-Z $ * + - . / : , 3 for every 2 bytes. A QR code stores those in its
//      "alphanumeric" mode, 5.5 dots a character instead of 8, so the code is smaller. (Its other two, space and
//      %, don't stay as they are in a link.)
// A link is  https://.../tracker/#1<the song>  : the 1 is the packing's version. If the packing ever changes,
// the new one gets a new number, and the page must still read the old ones: links people kept must keep working.
//
//   Share.pack(song)       -> a promise of the song as link text ("1...")
//   Share.unpack(text)     -> a promise of the song (an error if the link is broken)
//   Share.link(text)       -> the whole link
//   Share.qr(text)         -> the QR code (qrcode-generator, lib/qrcode.js), or null if it's too big for one

"use strict";

const Share = (function () {
    const LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-./:";
    const VERSION = "1";
    const HOME = "https://mtg101.github.io/Techno-bit/tracker/";
    const SongLib = typeof Song !== "undefined" ? Song : require("./song.js");

    async function squeeze(bytes, stream) {
        return new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(stream)).arrayBuffer());
    }

    // Bytes as letters: each 2 bytes (0-65535) as 3 letters (43 x 43 x 43 = 79,507 is enough); an odd last byte
    // as 2 (43 x 43 = 1,849).
    function toLetters(bytes) {
        let out = "";
        for (let i = 0; i < bytes.length; i += 2) {
            let n = i + 1 < bytes.length ? bytes[i] * 256 + bytes[i + 1] : bytes[i];
            const count = i + 1 < bytes.length ? 3 : 2;
            for (let k = 0; k < count; k++) {
                out += LETTERS[n % 43];
                n = Math.floor(n / 43);
            }
        }
        return out;
    }

    function fromLetters(text) {
        const bytes = [];
        for (let i = 0; i < text.length; i += 3) {
            const group = text.slice(i, i + 3);
            let n = 0;
            for (let k = group.length - 1; k >= 0; k--) {
                const d = LETTERS.indexOf(group[k]);
                if (d < 0) throw new Error("the link has a letter that doesn't belong");
                n = n * 43 + d;
            }
            if (group.length === 3 && n < 65536) bytes.push(n >> 8, n & 255);
            else if (group.length === 2 && n < 256) bytes.push(n);
            else throw new Error("the link is cut short or changed");
        }
        return new Uint8Array(bytes);
    }

    // 1. The song's text, a track at a time: its heading part (title, instruments, order...) as Save song.py
    // writes it, then each pattern as "=number rows" and 4 lines, one a track: its cells, ";" between (an empty
    // cell is nothing).
    function packText(song) {
        const text = SongLib.writeText(song);
        const start = text.indexOf("TECHNOBIT SONG"), end = text.indexOf("\n\npattern ");
        let out = text.slice(start, end);
        for (const num of Object.keys(song.patterns).map(Number).sort((a, b) => a - b)) {
            const rows = song.patterns[num];
            out += "\n=" + num + " " + rows.length;
            for (let v = 0; v < SongLib.VOICES; v++) {
                out += "\n" + rows.map(row => (SongLib.isEmptyCell(row[v]) ? "" : SongLib.cellText(row[v]))).join(";");
            }
        }
        return out;
    }

    // ...and back to the song's text, then read and checked as Open reads a song.py.
    function unpackText(packed) {
        const empty = SongLib.cellText(null);
        const cut = packed.indexOf("\n=");
        if (cut < 0) throw new Error("the link has no patterns");
        const out = ['SONG = """', packed.slice(0, cut)];
        for (const block of packed.slice(cut + 2).split("\n=")) {
            const lines = block.split("\n");
            const [num, count] = lines[0].split(" ").map(Number);
            const tracks = lines.slice(1, 1 + SongLib.VOICES).map(line => line.split(";"));
            if (tracks.length !== SongLib.VOICES || tracks.some(t => t.length !== count)) {
                throw new Error("pattern " + num + " in the link is broken");
            }
            out.push("", "pattern " + SongLib.two(num) + " rows=" + count);
            for (let r = 0; r < count; r++) {
                out.push((r < 10 ? "0" : "") + r + "  " + tracks.map(t => t[r] || empty).join("  "));
            }
        }
        out.push('"""', "");
        return SongLib.readText(out.join("\n"), "the link");
    }

    async function pack(song) {
        const bytes = await squeeze(new TextEncoder().encode(packText(song)), new CompressionStream("deflate-raw"));
        return VERSION + toLetters(bytes);
    }

    async function unpack(text) {
        text = decodeURIComponent(text).replace(/^#/, "").toUpperCase();
        if (text[0] !== VERSION) throw new Error("this link is from a newer tracker, or isn't a song");
        const squeezed = fromLetters(text.slice(1));
        let bytes;
        try {
            bytes = await squeeze(squeezed, new DecompressionStream("deflate-raw"));
        } catch (e) {
            throw new Error("the link is cut short or changed");
        }
        return unpackText(new TextDecoder().decode(bytes));
    }

    // The page's own address (so a copy of the page on another site links to itself), or the club's.
    function home() {
        if (typeof location !== "undefined" && /^https?:$/.test(location.protocol)) {
            return location.origin + location.pathname;
        }
        return HOME;
    }

    function link(text) {
        return home() + "#" + text;
    }

    // The QR code: the address in its byte mode, the song in alphanumeric (smaller). The lowest error correction
    // (L, 7%): a code on a screen isn't scratched or folded, and it keeps the code smallest.
    function qr(text) {
        const code = qrcode(0, "L");
        code.addData(home() + "#", "Byte");
        code.addData(text, "Alphanumeric");
        try {
            code.make();
        } catch (e) {
            return null;   // more than the biggest QR code holds
        }
        return code;
    }

    return {pack, unpack, link, qr, packText, unpackText};
})();

if (typeof module !== "undefined") module.exports = Share;
