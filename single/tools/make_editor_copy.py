"""Make the copy of the player for the micro:bit Python editor (python.microbit.org).

The player, single/player/main.py, is full of explanations: with them it's over 20 KB, more than the
micro:bit's 20 KB of file space. The editor doesn't make files smaller by itself, so this makes a copy without
the comments, in single/player/editor/, with the song next to it, compiled (song.bin, by compile_song.py). It also indents
with tabs instead of 4 spaces (1 byte a level instead of 4: Python only needs indents to be consistent, and
editors show a tab as wide as 4 spaces). Every line stays where it was (blank where a comment was), so the
line numbers in error messages still match the explained player.

The tracker page (tracker/) offers the same copy for download, and counts its size in its meter, so this also
writes it into tracker/board_player.js. And it puts the songs in songs/ into tracker/examples.js, for the page's
Examples menu (a page opened from disk can't read other files, so they go into it as a script).

Usage (from the single/ folder):
    python tools/make_editor_copy.py          make (or remake) the copy
    python tools/make_editor_copy.py --check  say whether the copy (and player/song.bin) is up to date, without
                                              changing anything

Plain Python 3, nothing to install.
"""

import ast
import io
import json
import os
import sys
import tokenize

sys.dont_write_bytecode = True  # no __pycache__ folder from importing the compiler
import compile_song  # noqa: E402 (after the line above, on purpose)

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYER = os.path.join(HERE, "..", "player")
EDITOR = os.path.join(PLAYER, "editor")
TRACKER_COPY = os.path.join(HERE, "..", "..", "tracker", "board_player.js")
EXAMPLES_COPY = os.path.join(HERE, "..", "..", "tracker", "examples.js")
SONGS = os.path.join(HERE, "..", "songs")
FIRST_EXAMPLE = "frere_jacques.py"  # the demo of the instruments and effects goes first in the menu
FIRST_LINE = "# The player without its comments, made by tools/make_editor_copy.py: read ../main.py for the explanations."

FILE_SPACE = 20 * 1024  # the micro:bit's file system, as the editor counts it
CHUNK = 128             # files are stored in 128-byte chunks...
CHUNK_DATA = 126        # ...each holding 126 bytes of the file (the first chunk a little less: it has the name)


def without_comments(text):
    """The program with its comments taken out by Python's own tokenizer (so a # inside a string stays), and
    the spaces at the ends of lines. Every line is kept, so line numbers still match."""
    text = text.replace("\r\n", "\n")
    lines = text.split("\n")
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.COMMENT:
            row, col = token.start
            lines[row - 1] = lines[row - 1][:col]
    return "\n".join(line.rstrip() for line in lines)


def with_tabs(text):
    """The program indented with a tab for each level instead of spaces (a tab is 1 byte; 4 spaces are 4).
    Python's own tokenizer finds each line's level, so it works whatever the indent was (4 spaces, 2...).
    Lines inside a string that runs over several lines are left alone: their spaces are part of the text.
    Every line stays where it was. Returns the text unchanged if the result isn't the same program."""
    lines = text.split("\n")
    depth = 0
    new_line = True
    level = {}           # line number -> its level, for the first line of each statement
    carried_on = {}      # line number -> its level, for the other lines of a statement (inside brackets)
    inside_string = set()
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.INDENT:
            depth += 1
        elif token.type == tokenize.DEDENT:
            depth -= 1
        elif token.type == tokenize.NEWLINE:
            new_line = True
        elif token.type not in (tokenize.NL, tokenize.COMMENT, tokenize.ENDMARKER):
            row = token.start[0]
            if token.type == tokenize.STRING and token.end[0] > row:
                inside_string.update(range(row + 1, token.end[0] + 1))
            if new_line:
                level[row] = depth
                new_line = False
            elif row not in level:
                carried_on.setdefault(row, depth + 1)
    for n in range(len(lines)):
        row = n + 1
        if row in inside_string or not lines[n].strip():
            continue
        if row in level:
            lines[n] = "\t" * level[row] + lines[n].lstrip(" \t")
        elif row in carried_on:
            lines[n] = "\t" * carried_on[row] + lines[n].lstrip(" \t")
    tabbed = "\n".join(lines)
    try:
        if ast.dump(ast.parse(tabbed)) == ast.dump(ast.parse(text)):
            return tabbed
    except SyntaxError:
        pass
    return text


def chunks(name, data):
    """How many chunks a file takes in the micro:bit's file system."""
    first = CHUNK - (3 + len(name)) - 1
    return 1 + max(0, -(-(len(data) - first) // CHUNK_DATA))


def make():
    """The editor copy's files: {name: text}."""
    with open(os.path.join(PLAYER, "main.py"), encoding="utf-8") as f:
        player = f.read()
    song = compile_song.pack(compile_song.read_text(os.path.join(PLAYER, "song.py")))
    stripped = without_comments(player)
    # The first line of the player is a comment, so it's blank now: the note about where this copy came from
    # goes there, and the line numbers still match.
    lines = stripped.split("\n")
    assert lines[0] == "", "the player's first line should be a comment"
    lines[0] = FIRST_LINE
    stripped = with_tabs("\n".join(lines))
    # It must still be good Python, and the same program as the explained player.
    assert ast.dump(ast.parse(stripped)) == ast.dump(ast.parse(player)), "the copy isn't the same program"
    return {"main.py": stripped.encode("utf-8"), "song.bin": song}


def tracker_copy(player):
    """tracker/board_player.js: the board copy of the player, as a piece of JavaScript text for the page."""
    return ("// The player for the micro:bit, as the tracker page offers it for download. Made by\n"
            "// single/tools/make_editor_copy.py from single/player/main.py: don't change it here.\n"
            "const BOARD_PLAYER = " + json.dumps(player.decode("utf-8")) + ";\n").encode("utf-8")


def examples_copy():
    """tracker/examples.js: every song in songs/, as text, for the page's Examples menu."""
    names = sorted(name for name in os.listdir(SONGS) if name.endswith(".py"))
    names.sort(key=lambda name: name != FIRST_EXAMPLE)
    examples = []
    for name in names:
        path = os.path.join(SONGS, name)
        song = compile_song.read_text(path)  # every example must be a good song
        with open(path, encoding="utf-8") as f:
            examples.append({"file": name, "title": song["title"], "text": f.read().replace("\r\n", "\n")})
    return ("// The example songs for the tracker page's menu: the songs in single/songs/. Made by\n"
            "// single/tools/make_editor_copy.py: don't change it here.\n"
            "const EXAMPLES = " + json.dumps(examples, indent=0) + ";\n").encode("utf-8")


def main(args):
    files = make()
    if "--check" in args:
        stale = []
        for name, data in files.items():
            path = os.path.join(EDITOR, name)
            if not os.path.exists(path):
                stale.append(name + " (missing)")
                continue
            with open(path, "rb") as f:
                if f.read().replace(b"\r\n", b"\n") != data:  # git may have changed the line endings
                    stale.append(name)
        if not os.path.exists(TRACKER_COPY) or open(TRACKER_COPY, "rb").read().replace(
                b"\r\n", b"\n") != tracker_copy(files["main.py"]):
            stale.append("tracker/board_player.js")
        if not os.path.exists(EXAMPLES_COPY) or open(EXAMPLES_COPY, "rb").read().replace(
                b"\r\n", b"\n") != examples_copy():
            stale.append("tracker/examples.js")
        if stale:
            print("The editor copy is out of date: " + ", ".join(stale) + ". Run: python tools/make_editor_copy.py")
            return 1
        print("The editor copy is up to date.")
        bin_path = os.path.join(PLAYER, "song.bin")
        if not os.path.exists(bin_path) or open(bin_path, "rb").read() != files["song.bin"]:
            print("But player/song.bin is out of date. Run: python tools/compile_song.py")
            return 1
        return 0
    os.makedirs(EDITOR, exist_ok=True)
    used = 0
    for name, data in files.items():
        with open(os.path.join(EDITOR, name), "wb") as f:
            f.write(data)
        size = len(data)
        used += chunks(name, data) * CHUNK
        print("Wrote player/editor/{} ({:,} bytes)".format(name, size))
    with open(TRACKER_COPY, "wb") as f:
        f.write(tracker_copy(files["main.py"]))
    print("Wrote tracker/board_player.js (the same player, for the tracker page)")
    with open(EXAMPLES_COPY, "wb") as f:
        f.write(examples_copy())
    print("Wrote tracker/examples.js (the songs in songs/, for the tracker page's Examples menu)")
    print("On the micro:bit they take {:,} of its {:,} bytes ({}%).".format(used, FILE_SPACE, used * 100 // FILE_SPACE))
    if used > FILE_SPACE:
        print("Too big: they won't fit on the micro:bit.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
