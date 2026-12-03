"""
xm.py - read and write Techno:bit .xm tunes. The shared toolkit for the other tools.

    from xm import read_xm, write_xm, techno_cell, note_name, note_number

An .xm file is a tracker tune (OpenMPT and other trackers open it). A Techno:bit tune follows the rules in
docs/tracker_format.md: 4 or 8 channels, 32-row patterns, speed 12 / tempo 150, instruments 1-10 (and a
tune's extra sounds from 11), no volume column, no effects.

Plain Python 3, nothing to install.
"""
import struct

LETTERS = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
NOTE_OFF = 97                    # the tracker's note-off, which becomes "x"
LOWEST, HIGHEST = 37, 84         # C-3 and B-6 (XM note numbers: C-0 = 1, C-4 = 49)
TOP_TRACKS_LOWEST = 53           # E-4: the lowest note for tracks 1 and 3 (the lead and the voice lane)

WAVES = {2: "kick", 3: "snare", 4: "clap", 5: "hat", 6: "openhat", 7: "crash"}
PITCHED_WAVES = {                # sounds that come in more than one pitch: the XM note picks which
    8: {49: "tom_lo", 56: "tom_hi"},                          # C-4 / G-4
    9: {49: "pew_lo", 61: "pew_hi"},                          # C-4 / C-5
    10: {53: "hoover_e", 58: "hoover_a"},                     # E-4 / A-4
    11: {49: "noise_lo", 56: "noise_mid", 61: "noise_hi"},    # C-4 / G-4 / C-5 (Manic Miner's own sounds)
}


def note_name(n):
    """XM note number -> Techno:bit note name: 49 -> 'C-4', 59 -> 'A#4'."""
    return LETTERS[(n - 1) % 12] + str((n - 1) // 12)


def note_number(name):
    """'C-4' or 'A#4' (also 'C4', 'Bb4') -> XM note number."""
    name = name.strip()
    letter, rest = name[0].upper(), name[1:]
    sharp = 0
    if rest[:1] in ("#", "-", "b"):
        sharp = {"#": 1, "-": 0, "b": -1}[rest[0]]
        rest = rest[1:]
    base = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[letter]
    return int(rest) * 12 + base + sharp + 1


def techno_cell(note, inst):
    """One XM cell (note, instrument) -> a Techno:bit cell: 'tone D-6', 'wave kick', 'x' or '-'.
    Returns None if the cell breaks the rules (the caller says where)."""
    if note == 0 and inst == 0:
        return "-"
    if note == NOTE_OFF:
        return "x"
    if note == 0 or inst == 0:
        return None
    if inst == 1:
        return "tone " + note_name(note) if LOWEST <= note <= HIGHEST else None
    if inst in WAVES:
        return "wave " + WAVES[inst]
    if inst in PITCHED_WAVES:
        name = PITCHED_WAVES[inst].get(note)
        return "wave " + name if name else None
    return None


# ------------------------------------------------------------------ reading
def read_xm(path):
    """Read an .xm file. Returns a dict:
        title, channels, speed, tempo, order (list of pattern numbers),
        patterns: patterns[p][row][channel] = (note, instrument, volume, effect, effect parameter),
        n_instruments, instruments (the raw instrument bytes, so a writer can copy them)."""
    data = open(path, "rb").read()
    if not data.startswith(b"Extended Module: "):
        raise ValueError(f"{path} is not an .xm file")
    title = data[17:37].rstrip(b"\0 ").decode("latin-1")
    header_size = struct.unpack("<I", data[60:64])[0]
    song_len, _restart, channels, n_patterns, n_instruments, _flags, speed, tempo = struct.unpack("<8H", data[64:80])
    order = list(data[80:80 + song_len])
    pos = 60 + header_size
    patterns = []
    for _ in range(n_patterns):
        head_len, _packing, rows, size = struct.unpack("<IBHH", data[pos:pos + 9])
        pos += head_len
        end = pos + size
        grid = [[(0, 0, 0, 0, 0)] * channels for _ in range(rows)]
        r = c = 0
        while pos < end:
            b = data[pos]
            pos += 1
            v = [0, 0, 0, 0, 0]
            if b & 0x80:
                for k in range(5):
                    if b & (1 << k):
                        v[k] = data[pos]
                        pos += 1
            else:
                v = [b] + list(data[pos:pos + 4])
                pos += 4
            if r < rows:
                grid[r][c] = tuple(v)
            c += 1
            if c == channels:
                c, r = 0, r + 1
        patterns.append(grid)
        pos = end
    return dict(title=title, channels=channels, speed=speed, tempo=tempo, order=order, patterns=patterns,
                n_instruments=n_instruments, instruments=data[pos:])


# ------------------------------------------------------------------ writing
def _pack(grid):
    out = bytearray()
    for row in grid:
        for cell in row:
            v = list(cell) + [0] * (5 - len(cell))
            flags = 0x80 | sum(1 << k for k in range(5) if v[k])
            out.append(flags)
            out += bytes(x for x in v if x)
    return bytes(out)


def write_xm(path, patterns, order, template, title="Techno:bit", speed=12, tempo=150):
    """Write an .xm file. patterns[p][row][channel] = (note, instrument) or (note, instrument, vol, fx, fxp);
    order = the pattern numbers in playing order. The instruments (the sounds you hear in OpenMPT) are copied
    from `template`, an existing Techno:bit .xm - any tune in mods/ will do (use mods/manic_miner.xm if you
    need instrument 11, the noise)."""
    t = read_xm(template)
    channels = len(patterns[0][0])
    head = b"Extended Module: " + title.encode("latin-1")[:20].ljust(20, b" ") + b"\x1a"
    head += b"Techno:bit tools".ljust(20, b" ") + struct.pack("<H", 0x0104)
    head += struct.pack("<I", 276)
    head += struct.pack("<8H", len(order), 0, channels, len(patterns), t["n_instruments"], 1, speed, tempo)
    head += bytes(order) + bytes(256 - len(order))
    body = b""
    for grid in patterns:
        packed = _pack(grid)
        body += struct.pack("<IBHH", 9, 0, len(grid), len(packed)) + packed
    open(path, "wb").write(head + body + t["instruments"])


def empty_pattern(channels=8, rows=32):
    return [[(0, 0)] * channels for _ in range(rows)]
