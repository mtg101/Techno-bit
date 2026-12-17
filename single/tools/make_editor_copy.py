"""Make the copy of the player for the micro:bit Python editor (python.microbit.org).

The player, single/player/main.py, is full of explanations: with them it's over 20 KB, more than the
micro:bit's 20 KB of file space. The editor doesn't make files smaller by itself, so this makes a copy without
the comments, in single/player/editor/, with the song next to it, compiled (song.bin, by compile_song.py). It also indents
with tabs instead of 4 spaces (1 byte a level instead of 4: Python only needs indents to be consistent, and
editors show a tab as wide as 4 spaces). Every line stays where it was (blank where a comment was), so the
line numbers in error messages still match the explained player.

The tracker page (tracker/) puts the player on the board itself (Send to micro:bit, Download .hex), so this also
writes it into tracker/board_player.js: a SHORTENED copy (our own names made short, spaces that aren't needed
taken out), so songs made in the page get about twice the room. Every line still stays where it was, so an error
on the board ("line 240") still points at the same line of the explained player. And it puts the songs in songs/ into tracker/examples.js, for the page's
Examples menu (a page opened from disk can't read other files, so they go into it as a script).

Usage (from the single/ folder):
    python tools/make_editor_copy.py          make (or remake) the copy
    python tools/make_editor_copy.py --check  say whether the copy (and player/song.bin) is up to date, without
                                              changing anything

Plain Python 3, nothing to install.
"""

import ast
import builtins
import io
import json
import keyword
import os
import re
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
FIRST_EXAMPLE = "korobeiniki.py"  # the best-known tune (the Tetris theme) goes first in the menu
FIRST_LINE = "# The player without its comments, made by tools/make_editor_copy.py: read ../main.py for the explanations."
OLED_COPY = os.path.join(HERE, "..", "..", "tracker", "board_oled.js")
OLED_FIRST_LINE = "# Techno:bit screen, shortened: read single/player/oled.py"
OLED_KEEP = ("start", "step", "EFFECT", "FLASH_TRACK")  # main.py calls start and step; the page sets the others
# The screen's variants: one effect in the blue part, with or without the beat flash. Named as the page names
# them: "tracker", "tracker+flash", "bars", ...
OLED_EFFECTS = ("tracker", "bars", "notes", "waves", "scope")
OLED_VARIANTS = [(effect,) + flash for effect in OLED_EFFECTS for flash in ((), ("flash",))]
STRIP_COPY = os.path.join(HERE, "..", "..", "tracker", "board_strip.js")
STRIP_FIRST_LINE = "# Techno:bit LED strip, shortened: read single/player/strip.py"
STRIP_KEEP = ("start", "step", "EFFECT", "LEDS")  # the page sets LEDS (how many the strip has)
STRIP_EFFECTS = ("meter", "rainbow", "tracks")  # the strip's effects: one copy each
SHORT_FIRST_LINE = "# Techno:bit player, shortened: read single/player/main.py"
KEEP = {"LOOPS"}  # names the shortened copy keeps (check_tracker.py sets LOOPS to play the song once)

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


def short_names():
    """Short names, shortest first: a, b, ... z, A ... Z, aa, ab ... (never a Python word or built-in name)."""
    letters = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
    size = 1
    while True:
        for n in range(len(letters) ** size):
            name = ""
            for k in range(size):
                name = letters[n % len(letters)] + name
                n //= len(letters)
            if not keyword.iskeyword(name) and not hasattr(builtins, name):
                yield name
        size += 1


def dense_bytes(data):
    """A bytes literal in as few characters as it can: printable characters as themselves, the rest as \\xNN
    (b"\\x41\\x42" becomes b"AB")."""
    out = ""
    for k, b in enumerate(data):
        c = chr(b)
        if 0x20 <= b < 0x7F and c not in '"\\':
            out += c
        else:
            out += "\\x%02x" % b
    return 'b"' + out + '"'


def shorten(text, also_keep=(), first_line=SHORT_FIRST_LINE, attributes=False):
    """The program with our own names made short and the spaces it doesn't need taken out, for the board copy
    the tracker page uses. Every line stays where it was, so line numbers in errors still match the player.
    Names that aren't ours stay as they are: Python's words and built-ins, names from modules (audio,
    display...), anything after a dot (.copyfrom), names given to a function by name (wait=True), KEEP, and
    also_keep (names another file uses: oled.py's start and step). With attributes, names after "self." are
    made short too (oled.py's), unless the same name also comes after some other dot (i2c.write, list.append).
    Checked: read back, it's the same program, token for token, apart from the names."""
    tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    keep = set(KEEP) | set(also_keep)
    count = {}
    after_self = set()   # names after "self."
    after_other = set()  # names after any other dot
    for n in range(2, len(tokens)):
        if tokens[n].type == tokenize.NAME and tokens[n - 1].string == ".":
            (after_self if tokens[n - 2].string == "self" else after_other).add(tokens[n].string)
    ours = after_self - after_other - keep if attributes else set()
    depth = 0
    importing = False
    for n, t in enumerate(tokens):
        if t.type == tokenize.NAME and t.string in ("import", "from"):
            importing = True
        if t.type == tokenize.NEWLINE:
            importing = False
        if t.type == tokenize.OP and t.string in "([{":
            depth += 1
        if t.type == tokenize.OP and t.string in ")]}":
            depth -= 1
        if t.type != tokenize.NAME or keyword.iskeyword(t.string) or hasattr(builtins, t.string):
            continue
        before = tokens[n - 1].string if n else ""
        after = tokens[n + 1].string if n + 1 < len(tokens) else ""
        if importing or (before == "." and t.string not in ours) or (depth and after == "=" and before in "(,"):
            keep.add(t.string)
        count[t.string] = count.get(t.string, 0) + 1
    # Our names, the most used first, so they get the shortest new names. A new name is never one we keep.
    mine = sorted((name for name in count if name not in keep), key=lambda name: -count[name])
    fresh = (name for name in short_names() if name not in keep)
    rename = {name: next(fresh) for name in mine}
    assert len(set(rename.values())) == len(rename), "two names were given the same short name"
    lines = text.split("\n")
    out = [""] * len(lines)
    statement_start = True
    previous = None
    for t in tokens:
        if t.type in (tokenize.NEWLINE, tokenize.ENDMARKER):
            statement_start = True
            continue
        if t.type in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
            continue
        assert t.start[0] == t.end[0], "a token over several lines: shorten() can't keep the lines"
        row = t.start[0] - 1
        word = rename.get(t.string, t.string) if t.type == tokenize.NAME else t.string
        if t.type == tokenize.STRING and t.string.startswith('b"'):
            word = dense_bytes(ast.literal_eval(t.string))
        if not out[row]:
            # The line's first word: a statement keeps its indent; a line inside brackets needs none.
            out[row] = (lines[row][:t.start[1]] if statement_start else "") + word
        else:
            a, b = out[row][-1], word[0]
            wordy = lambda c: c.isalnum() or c == "_"
            if (wordy(a) and (wordy(b) or t.type == tokenize.STRING)) or \
                    (previous.type == tokenize.OP and t.type == tokenize.OP and a + b in (
                        "==", "<=", ">=", "!=", "**", "//", "->", "<<", ">>", "+=", "-=", "*=", "/=", "%=",
                        "&=", "|=", "^=", "@=", ":=")) or (a == "." and b.isdigit()) or (a.isdigit() and b == "."):
                out[row] += " "
            out[row] += word
        statement_start = False
        previous = t
    out[0] = first_line
    short = "\n".join(out)
    # The same program: the same tokens in the same order, with the new names.
    def words(source, names):
        return [(t.type, names.get(t.string, t.string) if t.type == tokenize.NAME else
                 repr(ast.literal_eval(t.string)) if t.type == tokenize.STRING else t.string)
                for t in tokenize.generate_tokens(io.StringIO(source).readline)
                if t.type not in (tokenize.NL, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT, tokenize.NEWLINE)]
    assert words(short, {}) == words(text, rename), "the shortened copy isn't the same program"
    assert len(out) == len(lines)
    compile(short, "main.py", "exec")
    return short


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


def oled_variant(text, picked, all_effects=OLED_EFFECTS, first='EFFECT = "tracker"'):
    """oled.py (or strip.py) with only the picked effect and maybe the flash (("tracker",), ("bars", "flash")...):
    the lines between "# [names]" and "# [end]" stay only if one of the names was picked, and the EFFECT line says
    which effect it is. Blocks can be inside blocks."""
    picked = set(picked)
    effects = [e for e in all_effects if e in picked]
    assert len(effects) == 1, "a screen or strip has one effect"
    out = []
    stack = []
    for line in text.split("\n"):
        mark = re.fullmatch(r"\s*# \[([a-z ]+)\]\s*", line)
        if mark:
            names = mark.group(1).split()
            if names == ["end"]:
                stack.pop()
            else:
                stack.append(any(name in picked for name in names))
            out.append("")  # a blank line where the mark was: line numbers stay the same
            continue
        out.append(line if all(stack) else "")
    assert not stack, "a # [...] block has no # [end]"
    text = "\n".join(out)
    assert text.count(first) == 1, "the EFFECT line has changed"
    return text.replace(first, 'EFFECT = "%s"' % effects[0])


def oled_board_copy(picked):
    """The board copy of oled.py with only the picked effects, shortened (as the player is for the page)."""
    with open(os.path.join(PLAYER, "oled.py"), encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    return shorten(with_tabs(without_comments(oled_variant(text, picked))), OLED_KEEP, OLED_FIRST_LINE,
                   attributes=True)


def oled_tracker_copy():
    """tracker/board_oled.js: every variant of the screen's board copy, for the page to pick from."""
    variants = {"+".join(picked): oled_board_copy(picked) for picked in OLED_VARIANTS}
    return ("// The screen (single/player/oled.py) for the micro:bit, as the tracker page puts it on the board: one\n"
            "// shortened copy for each choice of effects. Made by single/tools/make_editor_copy.py: don't change\n"
            "// it here.\n"
            "const BOARD_OLED = " + json.dumps(variants, indent=0) + ";\n").encode("utf-8")


def strip_board_copy(effect):
    """The board copy of strip.py with only this effect, shortened."""
    with open(os.path.join(PLAYER, "strip.py"), encoding="utf-8") as f:
        text = f.read().replace("\r\n", "\n")
    return shorten(with_tabs(without_comments(oled_variant(text, (effect,), STRIP_EFFECTS, 'EFFECT = "meter"'))),
                   STRIP_KEEP, STRIP_FIRST_LINE, attributes=True)


def strip_tracker_copy():
    """tracker/board_strip.js: the strip's board copy for each effect, for the page to pick from."""
    variants = {effect: strip_board_copy(effect) for effect in STRIP_EFFECTS}
    return ("// The LED strip (single/player/strip.py) for the micro:bit, as the tracker page puts it on the board:\n"
            "// one shortened copy for each effect. Made by single/tools/make_editor_copy.py: don't change it here.\n"
            "const BOARD_STRIP = " + json.dumps(variants, indent=0) + ";\n").encode("utf-8")


def tracker_copy(player):
    """tracker/board_player.js: the board copy of the player, shortened, as a piece of JavaScript text for the page."""
    return ("// The player for the micro:bit, as the tracker page puts it on the board: shortened (names made short),\n"
            "// line for line the same as single/player/main.py. Made by single/tools/make_editor_copy.py: don't\n"
            "// change it here.\n"
            "const BOARD_PLAYER = " + json.dumps(shorten(player.decode("utf-8"))) + ";\n").encode("utf-8")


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
        if not os.path.exists(OLED_COPY) or open(OLED_COPY, "rb").read().replace(
                b"\r\n", b"\n") != oled_tracker_copy():
            stale.append("tracker/board_oled.js")
        if not os.path.exists(STRIP_COPY) or open(STRIP_COPY, "rb").read().replace(
                b"\r\n", b"\n") != strip_tracker_copy():
            stale.append("tracker/board_strip.js")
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
    short = len(shorten(files["main.py"].decode("utf-8")).encode("utf-8"))
    print("Wrote tracker/board_player.js (the same player shortened, for the tracker page: {:,} bytes)".format(short))
    with open(EXAMPLES_COPY, "wb") as f:
        f.write(examples_copy())
    print("Wrote tracker/examples.js (the songs in songs/, for the tracker page's Examples menu)")
    with open(OLED_COPY, "wb") as f:
        f.write(oled_tracker_copy())
    sizes = ", ".join("{} {:,}".format("+".join(picked), len(oled_board_copy(picked).encode("utf-8")))
                      for picked in OLED_VARIANTS)
    print("Wrote tracker/board_oled.js (the screen, shortened, for each choice of effects; bytes: " + sizes + ")")
    with open(STRIP_COPY, "wb") as f:
        f.write(strip_tracker_copy())
    sizes = ", ".join("{} {:,}".format(e, len(strip_board_copy(e).encode("utf-8"))) for e in STRIP_EFFECTS)
    print("Wrote tracker/board_strip.js (the LED strip, shortened, for each effect; bytes: " + sizes + ")")
    print("On the micro:bit they take {:,} of its {:,} bytes ({}%).".format(used, FILE_SPACE, used * 100 // FILE_SPACE))
    if used > FILE_SPACE:
        print("Too big: they won't fit on the micro:bit.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
