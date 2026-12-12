"""Compile a Techno:bit song: the text you write (song.py) -> packed bytes for the micro:bit (song.bin).

The text is for people: one row per line, every part written out, lined up with spaces. That's about 4.9 KB a
pattern, and the micro:bit has only about 20 KB for all its files, player included. Packed the way .xm files
pack their patterns (an empty cell is 1 byte; a cell with something in it is a byte saying which parts are
there, then only those parts), a pattern is about 0.5 KB, so a whole song fits.

The text stays the master copy: change song.py, then compile it again. The compiler also checks the song, so a
mistake gets an error with its line number here on the PC, not a crash on the micro:bit. What's in song.bin,
byte by byte, is in docs/song_format.md ("The compiled song").

Usage (from the single/ folder):
    python tools/compile_song.py                          player/song.py -> player/song.bin
    python tools/compile_song.py my_song.py               my_song.py -> my_song.bin
    python tools/compile_song.py my_song.py out.bin       ... or say where

Plain Python 3, nothing to install.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEXT_VERSION = 2      # the text format this compiler reads ("TECHNOBIT SONG 2")
PACKED_VERSION = 2    # the packed format it writes (the player checks this)
MAGIC = b"TBSONG"     # the first 6 bytes of every song.bin

VOICES = 4
NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
STOP = 97             # note code for "===" (1-96 are the notes C-0 to B-7, 0 is "...")
WAVES = ["square", "triangle", "saw", "noise"]  # in song.bin: 0-3; a drawn wave is 4
DRAWN = 4
# The envelopes, in the order they're packed: their lowest and highest numbers.
ENVELOPES = [("volume", 0, 64), ("pitch", -48, 48), ("duty", 1, 99)]
PITCH_OFFSET = 64     # a pitch is packed as pitch + 64, so it's never below 0
NO_LOOP = 255
EFFECT_CHARS = "0123456789ABCDEF"
PLAYED = ["0", "A", "B", "C", "D", "F", "EC", "ED"]  # the effects the player plays so far

# The flags byte at the start of each packed cell: which parts follow.
HAS_NOTE = 1
HAS_INSTRUMENT = 2
HAS_VOLUME = 4
HAS_EFFECT = 8


class SongError(ValueError):
    pass


def note_code(text):
    """'E-5' -> 53, '...' -> 0, '===' -> 97. None if it isn't a note."""
    if text == "...":
        return 0
    if text == "===":
        return STOP
    if len(text) == 3 and text[:2] in NOTE_NAMES and text[2] in "01234567":
        return NOTE_NAMES.index(text[:2]) + int(text[2]) * 12 + 1
    return None


def number(text, low, high, what):
    digits = text[1:] if text[:1] == "-" else text
    if not digits.isdigit() or not low <= int(text) <= high:
        raise SongError("{} should be a number from {} to {}, not '{}'".format(what, low, high, text))
    return int(text)


def envelope(parts, low, high, what):
    """'64 48 | 32 16' -> [[64, 48, 32, 16], 2]: the numbers, and where the loop starts (None: no loop)."""
    values = []
    loop = None
    for part in parts:
        if part.startswith("|"):
            if loop is not None:
                raise SongError("only one | in an envelope")
            loop = len(values)
            part = part[1:]
            if part == "":
                continue
        values.append(number(part, low, high, what))
    if not values:
        raise SongError("{} needs at least one number".format(what))
    if len(values) > 255:
        raise SongError("{} has more than 255 numbers".format(what))
    if loop is not None and loop >= len(values):
        raise SongError("a | needs numbers after it")
    return [values, loop]


def read_text(path):
    """Read and check a song written as text. Returns a dictionary with everything in it."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    song = {"title": "", "by": "", "message": [], "bpm": 125, "speed": 6, "restart": 0, "order": None,
            "instruments": {}, "patterns": {}}
    inside = False
    first = True
    pattern = None
    instrument = None     # the instrument whose lines we're reading
    for n, line in enumerate(lines, 1):
        try:
            if '"""' in line:
                if inside:
                    break
                inside = True
                continue
            if not inside:
                continue
            line = line.strip()
            if line == "" or line[0] == "#":
                continue
            parts = line.split()
            word = parts[0]
            if word not in ("instrument", "wave", "volume", "pitch", "duty"):
                instrument = None  # any other line ends the instrument
            if first:
                if parts[:2] != ["TECHNOBIT", "SONG"] or len(parts) != 3:
                    raise SongError("the first line should be TECHNOBIT SONG and a version number")
                version = number(parts[2], 1, 99, "the version")
                if version > TEXT_VERSION:
                    raise SongError("song format {} is too new for this compiler".format(parts[2]))
                if version < TEXT_VERSION:
                    raise SongError("this is a version {} song: version 2 changed how instruments are written "
                                    "(see docs/song_format.md, Instruments)".format(version))
                first = False
            elif word in ("title", "by"):
                song[word] = line[len(word) + 1:]
            elif word == "message":
                song["message"].append(line[8:])
            elif word == "bpm":
                song["bpm"] = number(parts[1], 32, 255, "bpm")
            elif word == "speed":
                song["speed"] = number(parts[1], 1, 31, "speed")
            elif word == "restart":
                song["restart"] = number(parts[1], 0, 255, "restart")
            elif word == "order":
                song["order"] = [number(p, 0, 255, "a pattern number") for p in parts[1:]]
            elif word == "instrument":
                if len(parts) != 3:
                    raise SongError("an instrument line is a number and a name: instrument 01 lead")
                num = number(parts[1], 1, 99, "an instrument number")
                if num in song["instruments"]:
                    raise SongError("instrument {:02d} is written twice".format(num))
                instrument = {"name": parts[2], "line": n, "wave": None, "volume": None, "pitch": None,
                              "duty": None}
                song["instruments"][num] = instrument
            elif word == "wave":
                if instrument is None:
                    raise SongError("a wave line belongs under an instrument line")
                if len(parts) < 2:
                    raise SongError("which wave? square, triangle, saw, noise, or 2-32 numbers from 0 to 15")
                if parts[1] == "square":
                    duty = number(parts[2], 1, 99, "the duty") if len(parts) > 2 else 50
                    if len(parts) > 3:
                        raise SongError("wave square takes one number: the duty")
                    instrument["wave"] = [0, duty]
                elif parts[1] in WAVES:
                    if len(parts) > 2:
                        raise SongError("wave {} takes no numbers".format(parts[1]))
                    instrument["wave"] = [WAVES.index(parts[1])]
                else:
                    if not parts[1].isdigit():
                        raise SongError("there's no wave called '{}': square, triangle, saw, noise, or 2-32 "
                                        "numbers from 0 to 15".format(parts[1]))
                    points = [number(p, 0, 15, "a point of a drawn wave") for p in parts[1:]]
                    if not 2 <= len(points) <= 32:
                        raise SongError("a drawn wave has 2 to 32 numbers, not {}".format(len(points)))
                    instrument["wave"] = [DRAWN] + points
            elif word in ("volume", "pitch", "duty"):
                if instrument is None:
                    raise SongError("a {} line belongs under an instrument line".format(word))
                low, high = [(lo, hi) for name, lo, hi in ENVELOPES if name == word][0]
                instrument[word] = envelope(parts[1:], low, high, word)
            elif word == "pattern":
                rows = 64
                for setting in parts[2:]:
                    if setting.startswith("rows="):
                        rows = number(setting[5:], 1, 256, "rows")
                    else:
                        raise SongError("unknown pattern setting '{}'".format(setting))
                num = number(parts[1], 0, 255, "a pattern number")
                if num in song["patterns"]:
                    raise SongError("pattern {:02d} is written twice".format(num))
                pattern = [[None] * VOICES for _ in range(rows)]  # each cell: [note, instrument, volume, effect]
                song["patterns"][num] = pattern
                last_row = -1
            elif word.isdigit():
                if pattern is None:
                    raise SongError("a row before any 'pattern' line")
                row = int(word)
                if row >= len(pattern):
                    raise SongError("row {} is past the end of the pattern ({} rows)".format(row, len(pattern)))
                if row <= last_row:
                    raise SongError("row {} comes after row {}: rows go in order".format(row, last_row))
                last_row = row
                if len(parts) != 1 + VOICES * 4:
                    raise SongError("a row is its number and 4 cells of 4 parts: {} parts here, not {}".format(
                        len(parts), 1 + VOICES * 4))
                for v in range(VOICES):
                    note, inst, vol, effect = parts[1 + v * 4:5 + v * 4]
                    cell = [0, 0, None, None]
                    cell[0] = note_code(note)
                    if cell[0] is None:
                        raise SongError("'{}' isn't a note (like C-4 or C#4, C-0 to B-7), ... or ===".format(note))
                    if inst != "..":
                        cell[1] = number(inst, 1, 99, "an instrument")
                        if cell[1] not in song["instruments"]:
                            raise SongError("instrument {} isn't defined (above the patterns)".format(inst))
                    if vol != "...":
                        if vol[0] != "v":
                            raise SongError("a volume is written v00 to v64, not '{}'".format(vol))
                        cell[2] = number(vol[1:], 0, 64, "a volume")
                    if effect != "...":
                        if len(effect) != 3 or effect[0] not in EFFECT_CHARS or any(
                                c not in EFFECT_CHARS for c in effect[1:]):
                            raise SongError("an effect is a character 0-F then two hex digits, not '{}'".format(effect))
                        cell[3] = effect
                    pattern[row][v] = cell
            else:
                raise SongError("I don't know what '{}' means".format(word))
        except SongError as e:
            raise SongError("{}, line {}: {}".format(os.path.basename(path), n, e))
    if first:
        raise SongError("{}: no song found between the triple quotes".format(os.path.basename(path)))
    for num, inst in song["instruments"].items():
        where = "{}, line {}: instrument {:02d}".format(os.path.basename(path), inst["line"], num)
        if inst["wave"] is None:
            raise SongError(where + " has no wave line")
        if inst["duty"] and inst["wave"][0] != 0:
            raise SongError(where + " has a duty line, but only wave square has a duty")
    if not song["order"]:
        raise SongError("{}: no order list".format(os.path.basename(path)))
    for p in song["order"]:
        if p not in song["patterns"]:
            raise SongError("{}: the order list plays pattern {:02d}, which isn't written".format(
                os.path.basename(path), p))
    if song["restart"] >= len(song["order"]):
        raise SongError("{}: restart {} is past the end of the order list".format(os.path.basename(path),
                                                                                   song["restart"]))
    return song


def packed_text(text):
    data = text.encode("utf-8")
    if len(data) > 255:
        raise SongError("too long (255 bytes at most): " + text[:30] + "...")
    return bytes([len(data)]) + data


def pack(song):
    """The song as bytes, for the player (the layout is in docs/song_format.md)."""
    out = bytearray(MAGIC)
    out += bytes([PACKED_VERSION, song["bpm"], song["speed"], song["restart"], len(song["order"])])
    out += bytes(song["order"])
    out += packed_text(song["title"]) + packed_text(song["by"])
    out.append(len(song["message"]))
    for line in song["message"]:
        out += packed_text(line)
    out.append(len(song["instruments"]))
    for num in sorted(song["instruments"]):
        inst = song["instruments"][num]
        out.append(num)
        wave = inst["wave"]
        out.append(wave[0])                        # 0 square, 1 triangle, 2 saw, 3 noise, 4 drawn
        if wave[0] == 0:
            out.append(wave[1])                    # the duty
        elif wave[0] == DRAWN:
            out.append(len(wave) - 1)              # how many points, then the points
            out += bytes(wave[1:])
        for name, low, high in ENVELOPES:          # volume, pitch, duty: each how many numbers (0 = none),
            env = inst[name]                       # where the loop starts (255 = none), then the numbers
            if env is None:
                out.append(0)
                continue
            values, loop = env
            out += bytes([len(values), NO_LOOP if loop is None else loop])
            out += bytes(v + PITCH_OFFSET if name == "pitch" else v for v in values)
    out.append(len(song["patterns"]))
    for num in sorted(song["patterns"]):
        rows = song["patterns"][num]
        out += bytes([num, len(rows) - 1])
        for row in rows:
            for cell in row:
                if cell is None:
                    out.append(0)
                    continue
                note, inst, vol, effect = cell
                flags = 0
                if note:
                    flags |= HAS_NOTE
                if inst:
                    flags |= HAS_INSTRUMENT
                if vol is not None:
                    flags |= HAS_VOLUME
                if effect:
                    flags |= HAS_EFFECT
                out.append(flags)
                if note:
                    out.append(note)
                if inst:
                    out.append(inst)
                if vol is not None:
                    out.append(vol)
                if effect:
                    # As the player keeps it: the effect's character 0-F plus 1, then the two hex digits as a number.
                    out += bytes([EFFECT_CHARS.index(effect[0]) + 1, int(effect[1:], 16)])
    return bytes(out)


def not_played(song):
    """The effects in the song that the player doesn't play yet: {effect: how many}."""
    found = {}
    for rows in song["patterns"].values():
        for row in rows:
            for cell in row:
                if cell and cell[3] and cell[3][0] not in PLAYED and cell[3][:2] not in PLAYED:
                    found[cell[3]] = found.get(cell[3], 0) + 1
    return found


def main(args):
    source = args[0] if args else os.path.join(HERE, "..", "player", "song.py")
    target = args[1] if len(args) > 1 else os.path.splitext(source)[0] + ".bin"
    try:
        song = read_text(source)
        data = pack(song)
    except SongError as e:
        print("Problem: " + str(e))
        return 1
    with open(target, "wb") as f:
        f.write(data)
    print("{} ({:,} bytes of text) -> {} ({:,} bytes)".format(os.path.basename(source), os.path.getsize(source),
                                                              os.path.basename(target), len(data)))
    print("{}: {} patterns, {} in the order list, {} instruments".format(
        song["title"] or "(no title)", len(song["patterns"]), len(song["order"]), len(song["instruments"])))
    skipped = not_played(song)
    if skipped:
        print("Effects the player doesn't play yet: " + ", ".join(
            "{} (x{})".format(e, k) for e, k in sorted(skipped.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
