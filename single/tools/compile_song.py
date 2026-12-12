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
TEXT_VERSION = 1      # the newest text format this compiler reads ("TECHNOBIT SONG 1")
PACKED_VERSION = 1    # the packed format it writes (the player checks this)
MAGIC = b"TBSONG"     # the first 6 bytes of every song.bin

VOICES = 4
NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]
STOP = 97             # note code for "===" (1-96 are the notes C-0 to B-7, 0 is "...")
SOUNDS = ["square", "kick", "snare", "hat"]
SETTINGS = {"volume": (0, 64), "duty": (1, 99)}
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
    if not text.isdigit() or not low <= int(text) <= high:
        raise SongError("{} should be a number from {} to {}, not '{}'".format(what, low, high, text))
    return int(text)


def read_text(path):
    """Read and check a song written as text. Returns a dictionary with everything in it."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    song = {"title": "", "by": "", "message": [], "bpm": 125, "speed": 6, "restart": 0, "order": None,
            "instruments": {}, "patterns": {}}
    inside = False
    first = True
    pattern = None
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
            if first:
                if parts[:2] != ["TECHNOBIT", "SONG"] or len(parts) != 3:
                    raise SongError("the first line should be TECHNOBIT SONG and a version number")
                if number(parts[2], 1, 99, "the version") > TEXT_VERSION:
                    raise SongError("song format {} is too new for this compiler".format(parts[2]))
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
                if len(parts) < 4:
                    raise SongError("an instrument needs a number, a name and a sound")
                num = number(parts[1], 1, 99, "an instrument number")
                if parts[3] not in SOUNDS:
                    raise SongError("unknown sound '{}': the sounds are {}".format(parts[3], ", ".join(SOUNDS)))
                for setting in parts[4:]:
                    name, _, value = setting.partition("=")
                    if name not in SETTINGS:
                        raise SongError("unknown setting '{}'".format(name))
                    number(value, SETTINGS[name][0], SETTINGS[name][1], name)
                song["instruments"][num] = " ".join(parts[2:])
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
        out.append(num)
        out += packed_text(song["instruments"][num])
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
