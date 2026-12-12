"""Make the copy of the player for the micro:bit Python editor (python.microbit.org).

The player, single/player/main.py, is full of explanations: with them it's 16.5 KB, and with a song (5 KB)
that's more than the micro:bit's 20 KB of file space. The editor doesn't take comments out by itself, so
this makes a copy without them, in single/player/editor/, with the song next to it. Every line stays where it
was (blank where a comment was), so the line numbers in error messages still match the explained player.

Usage (from the single/ folder):
    python tools/make_editor_copy.py          make (or remake) the copy
    python tools/make_editor_copy.py --check  say whether the copy is up to date, without changing it

Plain Python 3, nothing to install.
"""

import io
import os
import sys
import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
PLAYER = os.path.join(HERE, "..", "player")
EDITOR = os.path.join(PLAYER, "editor")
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


def chunks(name, data):
    """How many chunks a file takes in the micro:bit's file system."""
    first = CHUNK - (3 + len(name)) - 1
    return 1 + max(0, -(-(len(data) - first) // CHUNK_DATA))


def make():
    """The editor copy's files: {name: text}."""
    with open(os.path.join(PLAYER, "main.py"), encoding="utf-8") as f:
        player = f.read()
    with open(os.path.join(PLAYER, "song.py"), encoding="utf-8") as f:
        song = f.read().replace("\r\n", "\n")
    stripped = without_comments(player)
    # The first line of the player is a comment, so it's blank now: the note about where this copy came from
    # goes there, and the line numbers still match.
    lines = stripped.split("\n")
    assert lines[0] == "", "the player's first line should be a comment"
    lines[0] = FIRST_LINE
    stripped = "\n".join(lines)
    compile(stripped, "main.py", "exec")  # it must still be good Python
    return {"main.py": stripped, "song.py": song}


def main(args):
    files = make()
    if "--check" in args:
        stale = []
        for name, text in files.items():
            path = os.path.join(EDITOR, name)
            if not os.path.exists(path):
                stale.append(name + " (missing)")
                continue
            with open(path, encoding="utf-8") as f:  # reads \r\n as \n: git may have changed the line endings
                if f.read() != text:
                    stale.append(name)
        if stale:
            print("The editor copy is out of date: " + ", ".join(stale) + ". Run: python tools/make_editor_copy.py")
            return 1
        print("The editor copy is up to date.")
        return 0
    os.makedirs(EDITOR, exist_ok=True)
    used = 0
    for name, text in files.items():
        with open(os.path.join(EDITOR, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        size = len(text.encode("utf-8"))
        used += chunks(name, text.encode("utf-8")) * CHUNK
        print("Wrote player/editor/{} ({:,} bytes)".format(name, size))
    print("On the micro:bit they take {:,} of its {:,} bytes ({}%).".format(used, FILE_SPACE, used * 100 // FILE_SPACE))
    if used > FILE_SPACE:
        print("Too big: they won't fit on the micro:bit.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
