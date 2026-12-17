# Techno:bit single: a screen for the player (optional)
#
# Put this file on the micro:bit beside main.py and song.bin, with a 128x64 SSD1306 OLED screen on the I2C pins
# (VCC -> 3V, GND -> 0V, SCL -> pin 19, SDA -> pin 20), and the screen shows the song as it plays. Without this
# file, or without a screen, the song plays just the same.
#
# The screen: the two-colour kind is yellow for its top 16 rows and blue below.
#   - The yellow strip: the song's title, and where the song is: its place in the order list and the pattern.
#   - The blue part: one EFFECT:
#       tracker   6 rows of the pattern with the playing row lit up, scrolling as it plays
#       bars      a bar for each track, jumping with how loud it is, with a peak dot that falls slowly
#       notes     each track's note as a dot, high notes high, drawn across the screen like a heart monitor:
#                 the tune draws its own shape (runs, chords, the bass line)
#       waves     each track's wave as it is now, in 4 windows: square, triangle, saw and noise look different,
#                 and the window shows 4 ms of it (a high note fits more of its waves in), as loud as it is
#       scope     the sound going to the speaker, all 4 tracks mixed, as an oscilloscope shows it
#   - The BEAT FLASH (if it's on): the screen lights up bright on each note of one track (the drums, usually),
#     and fades back.
# Only the effect picked goes on the board, to save space: lines between "# [bars]" and "# [end]" are only for
# the bars, and so on ("# [tracker flash]": for either). tools/make_editor_copy.py cuts out the rest, sets the
# EFFECT line, and shortens what's left, for the tracker page to put on a board.
#
# The sound comes first. main.py plays the song with audio.play(..., wait=False): the speaker asks for each
# sound frame when it needs one, and MicroPython stops whatever this file is doing to make it. main.py's own
# loop calls step() over and over in the time left. Each step does one small thing: draws a new picture, or
# sends a small piece of one (a board test found 32 bytes at a time leaves the sound alone). A whole picture
# takes about 25 ms to send, so it goes a piece at a time, and only the parts that changed.
#
# The screen's dots come in 8 PAGES, each 8 rows of dots tall and 128 columns wide: one byte is one column of
# 8 dots in a page, the top dot in its lowest bit. Pages 0 and 1 are the yellow strip, pages 2 to 7 the blue.

from microbit import i2c, pin19, pin20
import time

EFFECT = "tracker"   # what the blue part shows: tracker, bars, notes, waves or scope (see above)
# [flash]
FLASH_TRACK = 4      # the beat flash: bright on each note of this track (1-4)
# [end]

WIDTH = 128
PAGES = 8
PIECE = 32           # bytes sent at a time: the board test's size
GIVE_UP = 20         # sends that fail one after another before the screen is left alone (a loose wire?)
# [bars]
BARS_EVERY = 30      # ms between pictures of the bars
FALL = 3             # how far (dots) a bar falls back each picture, when its track gets quieter
# [end]
# [notes]
NOTES_EVERY = 30     # ms between columns of the notes: across the screen in about 4 seconds
# [end]
# [waves scope]
PICTURE_EVERY = 40   # ms between pictures of the waves or the scope (at most: sending one takes about 50)
# [end]
# [flash]
DIM = 0x20           # with the beat flash on: the screen's brightness between beats (0-255; 0xCF is usual)
FADE = 24            # how much the flash fades every FLASH_EVERY ms
FLASH_EVERY = 15
# [end]

# The letters: 5 columns of 8 dots for each character from " " to "_" (space, punctuation, digits and capital
# letters: small letters are shown as capitals, to save space). Each byte is one column, the top dot in its
# lowest bit. The classic "glcdfont", as in Tinkertanker's MakeCode OLED extension
# (github.com/tinkertanker/pxt-oled-ssd1306, MIT licence, Copyright (c) Tinkertanker Pte Ltd).
FONT = (
    b"\x00\x00\x00\x00\x00\x00\x00\x5f\x00\x00\x00\x07\x00\x07\x00\x14\x7f\x14\x7f\x14\x24\x2a\x7f\x2a\x12\x23\x13\x08\x64\x62\x36\x49\x56\x20\x50\x00\x08\x07\x03\x00"
    b"\x00\x1c\x22\x41\x00\x00\x41\x22\x1c\x00\x2a\x1c\x7f\x1c\x2a\x08\x08\x3e\x08\x08\x00\x80\x70\x30\x00\x08\x08\x08\x08\x08\x00\x00\x60\x60\x00\x20\x10\x08\x04\x02"
    b"\x3e\x51\x49\x45\x3e\x00\x42\x7f\x40\x00\x72\x49\x49\x49\x46\x21\x41\x49\x4d\x33\x18\x14\x12\x7f\x10\x27\x45\x45\x45\x39\x3c\x4a\x49\x49\x31\x41\x21\x11\x09\x07"
    b"\x36\x49\x49\x49\x36\x46\x49\x49\x29\x1e\x00\x00\x14\x00\x00\x00\x40\x34\x00\x00\x00\x08\x14\x22\x41\x14\x14\x14\x14\x14\x00\x41\x22\x14\x08\x02\x01\x59\x09\x06"
    b"\x3e\x41\x5d\x59\x4e\x7c\x12\x11\x12\x7c\x7f\x49\x49\x49\x36\x3e\x41\x41\x41\x22\x7f\x41\x41\x41\x3e\x7f\x49\x49\x49\x41\x7f\x09\x09\x09\x01\x3e\x41\x41\x51\x73"
    b"\x7f\x08\x08\x08\x7f\x00\x41\x7f\x41\x00\x20\x40\x41\x3f\x01\x7f\x08\x14\x22\x41\x7f\x40\x40\x40\x40\x7f\x02\x1c\x02\x7f\x7f\x04\x08\x10\x7f\x3e\x41\x41\x41\x3e"
    b"\x7f\x09\x09\x09\x06\x3e\x41\x51\x21\x5e\x7f\x09\x19\x29\x46\x26\x49\x49\x49\x32\x03\x01\x7f\x01\x03\x3f\x40\x40\x40\x3f\x1f\x20\x40\x20\x1f\x3f\x40\x38\x40\x3f"
    b"\x63\x14\x08\x14\x63\x03\x04\x78\x04\x03\x61\x59\x49\x4d\x43\x00\x7f\x41\x41\x41\x02\x04\x08\x10\x20\x00\x41\x41\x41\x7f\x04\x02\x01\x02\x04\x40\x40\x40\x40\x40"
)

# The same letters ready to use: 6 columns each (the 5, then a gap), and a lit-up copy (dark letters on a lit
# bar), made once here. A line of text is then joined from them in one go (fast), not dot by dot.
LETTERS = bytearray(64 * 6)
for i in range(64):
    for k in range(5):
        LETTERS[i * 6 + k] = FONT[i * 5 + k]
LIT_LETTERS = bytearray(64 * 6)
for i in range(64 * 6):
    LIT_LETTERS[i] = LETTERS[i] ^ 0xFF
LETTERS = bytes(LETTERS)
LIT_LETTERS = bytes(LIT_LETTERS)

# Things a picture needs, made once here and used again and again. Python makes a new object for every piece
# of text, list or bytes; they pile up, and then MicroPython stops to clear them away (about 4 ms, and the
# sound can't interrupt it). So drawing a picture makes as little new as it can.
GO_TO_PAGE = [bytes((0x00, 0x21, 0, WIDTH - 1, 0x22, p, p)) for p in range(PAGES)]  # columns 0-127, page p
# [tracker]
PAD = (b"\x00" * 10, b"\xff" * 10)  # the 10 columns before and after a row: plain, lit
DIGITS = ([LETTERS[(48 - 32 + d) * 6:(48 - 32 + d) * 6 + 6] for d in range(10)],
          [LIT_LETTERS[(48 - 32 + d) * 6:(48 - 32 + d) * 6 + 6] for d in range(10)])
NOTE_NAMES = "C-C#D-D#E-F-F#G-G#A-A#B-"
# [end]
# [waves scope]
BLANK_PAGE = b"\x40" + b"\x00" * WIDTH  # a blue page with nothing on it, to draw on
# [end]
# [tracker flash notes]

# How main.py's song.bin packs a cell (see docs/song_format.md): a byte of flags, then the parts it has.
HAS_NOTE = 1
STOP = 97            # the note code for "===" (stop)
# [end]

# The screen's set-up: each number is a command for it.
SET_UP = bytes((0x00,         # 0x00 first: "commands follow"
                0xAE,         # screen off while setting up
                0xD5, 0x80,   # its clock
                0xA8, 0x3F,   # 64 rows
                0xD3, 0x00,   # no offset
                0x40,         # start at row 0
                0x8D, 0x14,   # turn on its own voltage booster
                0x20, 0x00,   # fill left to right, then page by page
                0xA1, 0xC8,   # the right way up
                0xDA, 0x12,   # how the rows are wired
                0x81, 0xCF,   # brightness
                0xD9, 0xF1,
                0xDB, 0x40,
                0xA4,         # show what's in its memory
                0xA6,         # lit dots on black
                0xAF))        # screen on


def start(song, patterns, song_data, now, voice_note, voice_level, voice_sound, outs):
    # Called by main.py before the song starts. Returns the screen, or None if no screen answers (then the
    # song plays without one).
    try:
        i2c.init(freq=400000, scl=pin19, sda=pin20)  # fast I2C; only pins 19 and 20 work for it
        found = i2c.scan()
    except OSError:
        return None
    for address in (0x3C, 0x3D):  # the two addresses these screens use
        if address in found:
            return Screen(address, song, patterns, song_data, now, voice_note, voice_level, voice_sound, outs)
    print("No screen found (oled.py is here, but no screen answered): playing without one")
    return None


class Screen:
    def __init__(self, address, song, patterns, song_data, now, voice_note, voice_level, voice_sound, outs):
        self.address = address
        self.song = song
        self.patterns = patterns
        self.data = song_data
        self.now = now
        # [bars notes]
        self.voice_note = voice_note
        # [end]
        # [bars waves]
        self.voice_level = voice_level
        # [end]
        # [waves]
        self.voice_sound = voice_sound
        # [end]
        # [scope]
        self.outs = outs
        # [end]
        # The picture: one bytearray a page, a 0x40 first ("dots follow") and then its 128 columns, so a
        # whole page goes in one send. A piece from the middle of a page needs a 0x40 just before it: send()
        # puts one there for a moment. Drawing a page makes a new bytearray for it (see line()).
        self.changed = [True] * PAGES  # pages the screen hasn't been sent yet
        self.pages = [None] * PAGES
        self.views = [None] * PAGES
        self.blank = bytearray(self.line("", 0))  # an empty page
        for p in range(PAGES):
            self.put(p, self.blank)
        self.sending = -1              # the page being sent, a piece at a time (-1: none)
        self.at = 0                    # where in it the next piece starts
        self.set_up = False
        self.misses = 0                # sends in a row that failed
        self.place_seen = -1           # the order list position shown in the yellow strip
        # [tracker flash]
        self.rows_of = -1              # the pattern whose rows' places are in self.row_starts
        self.rows = 0                  # how many rows it has
        self.row_starts = [0] * 64     # where each row starts (more places if a pattern has more rows)
        self.codes = [0, 0, 0, 0]      # a row's 4 note codes (see notes())
        # [end]
        # [tracker]
        self.row_seen = -1             # now[3] when the picture was last drawn
        self.words = ([None] * 98, [None] * 98)  # each note's dots, plain and lit, drawn once (see word())
        self.parts = [b"\x40", b"", b"", b"", b"", b"", b"", b"", b""]  # a row's pieces (see row_page())
        self.kept_rows = [-1] * 6      # the rows on the screen, and their plain pages (see draw_tracker())
        self.kept_pages = [None] * 6
        self.next_rows = [-1] * 6
        self.next_pages = [None] * 6
        # [end]
        # [bars notes waves scope]
        self.drawn_at = 0              # when (ms) the last picture was drawn
        # [end]
        # [bars]
        self.height = [0] * 4          # each bar's height and peak dot (dots, 0-48)
        self.peak = [0] * 4
        self.bar_bytes = [-1] * 24     # each bar's byte in each blue page, as last drawn (6 pages x 4 bars)
        self.bar_pieces = {}           # a bar's 28 columns, for each byte it can be (see make_pieces())
        self.bar_parts = [b"\x40", b"\x00\x00", b"", b"\x00" * 4, b"", b"\x00" * 4, b"", b"\x00" * 4, b"", b"\x00\x00"]
        # [end]
        # [notes]
        self.low = 49                  # the song's lowest and highest notes (see make_pieces())
        self.high = 49
        self.x = 0                     # the column the next notes go in
        self.column = [0] * 6          # its byte in each blue page
        # The columns x to x+3, blue pages only: the new column, then 3 blank ones (the gap that moves ahead).
        self.window_command = bytearray((0x00, 0x21, 0, 3, 0x22, 2, 7))
        self.window = bytearray(1 + 6 * 4)  # 0x40, then each page's 4 columns
        self.window[0] = 0x40
        # [end]
        # [waves scope]
        self.canvas = [None] * 6       # the blue pages of the picture being drawn
        # [end]
        # [scope]
        self.ys = [0] * 33             # the scope's 33 samples, as heights
        # [end]
        # [flash]
        self.beat_seen = -1            # now[3] when the beat flash last looked at a row
        self.bright = DIM              # the brightness now
        self.sent_bright = -1          # the brightness the screen was last told
        self.flash_at = 0
        self.flash_command = bytearray((0x00, 0x81, 0))  # "brightness:", then how bright
        # [end]
        self.make_pieces()
        title = song["title"][:21]
        self.put(0, bytearray(self.line(title, (WIDTH - len(title) * 6) // 2)))

    # --- Sending ---

    def write(self, buffer):
        # One send. A failed one (a loose wire?) counts as a miss; after GIVE_UP in a row, the screen is left
        # alone. The next send after a miss sets the screen up again first, in case it lost power.
        try:
            if not self.set_up:
                i2c.write(self.address, SET_UP)
                self.set_up = True
                # [flash]
                self.sent_bright = -1  # setting up puts the usual brightness back: the flash sends its own again
                # [end]
            i2c.write(self.address, buffer)
            self.misses = 0
            return True
        except OSError:
            self.set_up = False
            self.misses = self.misses + 1
            return False

    def send(self):
        # Send the next piece of the picture: the start of a changed page ("go to page p"), or a piece of it.
        # False if there's nothing to send.
        if self.sending < 0:
            p = 0
            while p < PAGES and not self.changed[p]:
                p = p + 1
            if p == PAGES:
                return False
            # Columns 0-127, page p only: the pieces after this fill it from the left.
            if self.write(GO_TO_PAGE[p]):
                self.changed[p] = False  # (if it changes again while being sent, it's sent again after)
                self.sending = p
                self.at = 0
            return True
        page = self.pages[self.sending]
        a = self.at
        keep = page[a]
        page[a] = 0x40  # "dots follow", just before this piece (for the first piece it's already there)
        if not self.write(self.views[self.sending][a:a + PIECE + 1]):
            self.changed[self.sending] = True  # try the whole page again
            self.sending = -1
        page[a] = keep
        self.at = a + PIECE
        if self.at >= WIDTH:
            self.sending = -1
        return True

    # --- Drawing ---

    def line(self, words, x, lit=False):
        # A page's worth of text: words from column x, 6 columns a letter. Lit: dark letters on a lit bar.
        # The pieces are joined in one go: Python's join is fast, where setting 128 dots one by one is slow.
        letters = LIT_LETTERS if lit else LETTERS
        blank = b"\xff" if lit else b"\x00"
        parts = [b""] * (len(words) + 2)  # made its full size at once: a list that grows asks for memory again
        parts[0] = b"\x40"
        parts[1] = blank * x
        k = 2
        for ch in words:
            c = ord(ch)
            if 97 <= c <= 122:
                c = c - 32  # a small letter: shown as a capital
            c = c - 32
            if c < 0 or c > 63:
                c = 31  # "?" for anything else the font doesn't have
            parts[k] = letters[c * 6:c * 6 + 6]
            k = k + 1
        page = b"".join(parts)
        if len(page) < WIDTH + 1:
            page = page + blank * (WIDTH + 1 - len(page))
        return page[:WIDTH + 1]  # bytes: join only takes bytes, so pieces stay bytes; a page is made a bytearray

    def put(self, p, page):
        # Page p of the picture is now this one: it's sent when it's its turn.
        self.pages[p] = page
        self.views[p] = memoryview(page)
        self.changed[p] = True

    # [tracker flash]
    def notes(self, at):
        # The 4 note codes of the row whose packed cells start at byte "at" (0: no note), into self.codes.
        data = self.data
        codes = self.codes
        for v in range(4):
            flags = data[at]
            at = at + 1
            codes[v] = data[at] if flags & HAS_NOTE else 0
            at = at + (flags & 1) + (flags >> 1 & 1) + (flags >> 2 & 1) + (flags >> 3 & 1) * 2
        return codes

    def find_rows(self, number):
        # Where each row of pattern "number" starts in song.bin: rows are different lengths (an empty cell is
        # one byte, a full one six), so the only way is to step through them. Kept for the pattern playing.
        rows, at = self.patterns[number]
        data = self.data
        if rows > len(self.row_starts):
            self.row_starts = [0] * rows
        starts = self.row_starts
        for r in range(rows):
            starts[r] = at
            for v in range(4):
                flags = data[at]
                at = at + 1 + (flags & 1) + (flags >> 1 & 1) + (flags >> 2 & 1) + (flags >> 3 & 1) * 2
        self.rows = rows
        self.rows_of = number

    def pattern(self, number):
        # Make sure the rows' places are for this pattern (see find_rows).
        if number != self.rows_of:
            self.find_rows(number)
            # [tracker]
            for k in range(6):
                self.kept_rows[k] = -1
            # [end]
    # [end]

    def make_pieces(self):
        # The pieces pictures are made of, all made now, before the song plays. Made while it plays, they'd land
        # in the gaps between the player's own short-lived bits, and stay there, leaving the free memory in
        # pieces too small to use (a MemoryError, with plenty free).
        # [tracker notes]
        # Every note the song plays: a look through all its patterns. The tracker view draws each one, plain and
        # lit; the notes find the lowest and highest, to fit the song's notes to the screen's height.
        data = self.data
        low = 255
        high = 0
        for number in self.patterns:
            rows, at = self.patterns[number]
            for r in range(rows):
                for v in range(4):
                    flags = data[at]
                    if flags & HAS_NOTE:
                        code = data[at + 1]
                        # [tracker]
                        self.word(code, 0)
                        self.word(code, 1)
                        # [end]
                        if code != STOP:
                            low = min(low, code)
                            high = max(high, code)
                    at = at + 1 + (flags & 1) + (flags >> 1 & 1) + (flags >> 2 & 1) + (flags >> 3 & 1) * 2
        # [tracker]
        self.word(0, 0)
        self.word(0, 1)
        # [end]
        # [notes]
        if low <= high:
            self.low = low
            self.high = high
        # [end]
        # [end]
        # [bars]
        # Every byte a bar can be: k dots filled from the bottom, maybe with a peak dot above them.
        for k in range(9):
            fill = (0xFF << (8 - k)) & 0xFF
            self.bar_piece(fill)
            for dot in range(8 - k):
                self.bar_piece(fill | (1 << dot))
        # [end]
        pass  # (the waves and the scope have no pieces to make: this keeps the function whole without the rest)

    # [bars]
    def bar_piece(self, byte):
        # A bar's 28 columns, all this byte: made once (see make_pieces).
        piece = self.bar_pieces.get(byte)
        if piece is None:
            piece = bytes((byte,)) * 28
            self.bar_pieces[byte] = piece
        return piece
    # [end]

    # [tracker]
    def word(self, code, lit):
        # A cell's dots: a gap and its note (" C-4", " ...", " ==="), plain or lit. Each is drawn the first time
        # it's needed and kept (in a list made at the start, so nothing grows), so a row is just pieces joined.
        dots = self.words[lit][code]
        if dots is None:
            if code == 0:
                text = " ..."
            elif code == STOP:
                text = " ==="
            else:
                n = (code - 1) % 12 * 2
                text = " " + NOTE_NAMES[n:n + 2] + str((code - 1) // 12)
            dots = self.line(text, 0, lit)[1:25]
            self.words[lit][code] = dots
        return dots

    def row_page(self, r, lit):
        # Row r of the playing pattern as a page: its number and its 4 notes, plain or lit. The pieces go in a
        # list kept for this, joined in one go.
        parts = self.parts
        parts[1] = PAD[lit]
        digits = DIGITS[lit]
        parts[2] = digits[r // 10 % 10]
        parts[3] = digits[r % 10]
        codes = self.notes(self.row_starts[r])
        for v in range(4):
            parts[4 + v] = self.word(codes[v], lit)
        parts[8] = PAD[lit]
        return bytearray(b"".join(parts))
    # [end]

    def draw_place(self):
        # The yellow strip's second line, if the song has moved on in the order list.
        position = self.now[0]
        if position != self.place_seen:
            self.place_seen = position
            self.put(1, bytearray(self.line("pos {:02d}/{:02d}  pat {:02d}".format(
                position, len(self.song["order"]), self.now[1]), 4)))

    # [tracker]
    def draw_tracker(self):
        # The tracker view: a new picture when a new row has started.
        now = self.now
        number, row = now[1], now[2]
        self.pattern(number)
        # 2 rows before the playing row, it (lit), and 3 after. Each row's plain page is kept while it's on the
        # screen (kept_rows/kept_pages), so usually only the row coming in at the bottom and the lit one are
        # drawn: the rest just move up a line. The lists for the next picture are made once and swapped.
        rows = self.kept_rows
        pages = self.kept_pages
        new_rows = self.next_rows
        new_pages = self.next_pages
        for line in range(6):
            r = row - 2 + line
            plain = None
            for k in range(6):
                if rows[k] == r:
                    plain = pages[k]
            if r < 0 or r >= self.rows:
                page = self.blank
            elif line == 2:
                page = self.row_page(r, 1)
            else:
                if plain is None:
                    plain = self.row_page(r, 0)
                page = plain
            new_rows[line] = r if plain is not None else -1
            new_pages[line] = plain
            if self.pages[2 + line] is not page:
                self.put(2 + line, page)
        self.kept_rows, self.next_rows = new_rows, rows
        self.kept_pages, self.next_pages = new_pages, pages
    # [end]

    # [bars]
    def draw_bars(self):
        # The bars: one for each track, as tall as it's loud (up to the 48 dots of the blue part). A bar jumps up
        # at once and falls back FALL dots a picture, so a drum's hit shows; its peak dot falls 1 dot a picture.
        notes = self.voice_note
        levels = self.voice_level
        height = self.height
        peak = self.peak
        for v in range(4):
            h = int(levels[v] * 48) if notes[v] else 0
            if h > 48:
                h = 48
            h = max(h, height[v] - FALL)
            height[v] = h
            peak[v] = max(h, peak[v] - 1)
        # Each blue page, top to bottom: the byte for each bar's part of it. A byte's top dot is its lowest bit,
        # so a bar filling k dots from the bottom of a page is the top k bits: 0xFF << (8 - k).
        old = self.bar_bytes
        parts = self.bar_parts
        for p in range(6):
            top = p * 8
            same = True
            for v in range(4):
                fill = top + 8 - (48 - height[v])  # dots of this page under the bar's top
                fill = 0 if fill < 0 else 8 if fill > 8 else fill
                byte = (0xFF << (8 - fill)) & 0xFF
                dot = 48 - peak[v] - top           # the peak dot's row in this page
                if peak[v] > height[v] and 0 <= dot < 8:
                    byte = byte | (1 << dot)
                if old[p * 4 + v] != byte:
                    old[p * 4 + v] = byte
                    same = False
                parts[2 + v * 2] = self.bar_piece(byte)
            if not same:
                self.put(2 + p, bytearray(b"".join(parts)))
    # [end]

    # [notes]
    def draw_notes(self):
        # The notes: one new column, a dot for each track's note at its height (the song's lowest note at the
        # bottom, its highest at the top), then a gap of 3 blank columns ahead of it, wiping what was there.
        # Only those 4 columns are sent, straight away (25 bytes): the rest of the picture stays on the screen.
        column = self.column
        for p in range(6):
            column[p] = 0
        notes = self.voice_note
        spread = max(1, self.high - self.low)
        for v in range(4):
            code = notes[v]
            if code:
                y = 47 - (code - self.low) * 47 // spread
                y = 0 if y < 0 else 47 if y > 47 else y
                column[y >> 3] = column[y >> 3] | (1 << (y & 7))
        window = self.window
        for p in range(6):
            window[1 + p * 4] = column[p]
        x = self.x
        command = self.window_command
        command[2] = x
        command[3] = x + 3
        if self.write(command) and self.write(window):
            self.x = x + 1 if x < WIDTH - 4 else 0
    # [end]

    # [waves scope]
    def new_canvas(self):
        # Fresh blue pages to draw on.
        for p in range(6):
            self.canvas[p] = bytearray(BLANK_PAGE)

    def span(self, x, a, b):
        # Light the dots in column x from height a to height b (0 = the top of the blue part, 47 the bottom):
        # a line from one point of a wave to the next, so steep parts stay joined up.
        if a > b:
            a, b = b, a
        p = a >> 3
        while p <= b >> 3:
            top = p * 8
            low = a - top if a > top else 0
            high = b - top if b < top + 7 else 7
            page = self.canvas[p]
            page[x + 1] = page[x + 1] | ((0xFF << low) & (0xFF >> (7 - high)))
            p = p + 1

    def show_canvas(self):
        for p in range(6):
            self.put(2 + p, self.canvas[p])
    # [end]

    # [waves]
    def draw_waves(self):
        # Each track's wave: the first 30 samples of the sound it's playing (4 ms), as loud as it's playing, in
        # a window 30 columns wide. The middle of a window is silence; a quiet track's wave is flatter.
        self.new_canvas()
        for v in range(4):
            samples = self.voice_sound[v][0]
            level = self.voice_level[v]
            last = -1
            for i in range(30):
                y = 23 - int((samples[i] - 128) * level * 23 / 31)
                self.span(v * 32 + 1 + i, y if last < 0 else last, y)
                last = y
        self.show_canvas()
    # [end]

    # [scope]
    def draw_scope(self):
        # The sound going to the speaker: the frame just made (32 samples, 4 ms) and the one before it. Like an
        # oscilloscope's trigger, the picture starts where the sound rises through the middle (the first time
        # it does), so a steady note stays still. 32 samples from there, 4 columns each, joined up.
        latest = self.now[4]
        if latest is None:
            return
        outs = self.outs
        before = outs[0] if latest is outs[1] else outs[1]
        start = 0
        for i in range(31):
            if before[i] < 128 <= before[i + 1]:
                start = i
                break
        ys = self.ys
        for j in range(33):
            k = start + j
            s = before[k] if k < 32 else latest[k - 32]
            ys[j] = (255 - s) * 47 // 255  # 0-255 as a height: 255 at the top, 0 at the bottom
        self.new_canvas()
        last = ys[0]
        for x in range(WIDTH):
            j = x >> 2
            f = x & 3
            y = (ys[j] * (4 - f) + ys[j + 1] * f) // 4  # between two samples: part way from one to the next
            self.span(x, last, y)
            last = y
        self.show_canvas()
    # [end]

    # --- Each step ---

    def step(self):
        # main.py calls this over and over while the song plays. One small thing each time.
        if self.misses >= GIVE_UP:
            time.sleep_ms(20)  # the screen stopped answering: leave it, and let the song play on
            return
        ms = time.ticks_ms()
        # [flash]
        if self.flash(ms):
            return
        # [end]
        if self.sending >= 0 or any(self.changed):
            self.send()
            return
        # The last picture is all sent: the next one, if it's time. (Each effect checks it's the one picked: in
        # this full file they're all here; in the board's copies only the one picked is left.)
        # [tracker]
        if EFFECT == "tracker" and self.now[3] != self.row_seen:
            # A new row: the tracker view moves on. (In a fast song, rows that come while a picture is still
            # being sent are skipped: the screen shows the newest row it can.)
            self.row_seen = self.now[3]
            self.draw_place()
            self.draw_tracker()
            return
        # [end]
        # [bars]
        if EFFECT == "bars" and time.ticks_diff(ms, self.drawn_at) >= BARS_EVERY:
            self.drawn_at = ms
            self.draw_place()
            self.draw_bars()
            return
        # [end]
        # [notes]
        if EFFECT == "notes" and time.ticks_diff(ms, self.drawn_at) >= NOTES_EVERY:
            self.drawn_at = ms
            self.draw_place()
            self.draw_notes()
            return
        # [end]
        # [waves]
        if EFFECT == "waves" and time.ticks_diff(ms, self.drawn_at) >= PICTURE_EVERY:
            self.drawn_at = ms
            self.draw_place()
            self.draw_waves()
            return
        # [end]
        # [scope]
        if EFFECT == "scope" and time.ticks_diff(ms, self.drawn_at) >= PICTURE_EVERY:
            self.drawn_at = ms
            self.draw_place()
            self.draw_scope()
            return
        # [end]
        time.sleep_ms(1)  # nothing to do: wait a moment

    # [flash]
    def flash(self, ms):
        # The beat flash: full brightness when a row with a note on FLASH_TRACK starts, then fading back to DIM.
        # True if it sent something (that's this step's one thing).
        now = self.now
        if now[3] != self.beat_seen:
            self.beat_seen = now[3]
            self.pattern(now[1])
            code = self.notes(self.row_starts[now[2]])[FLASH_TRACK - 1]
            if code and code != STOP:
                self.bright = 0xFF
        elif self.bright > DIM and time.ticks_diff(ms, self.flash_at) >= FLASH_EVERY:
            self.flash_at = ms
            self.bright = max(DIM, self.bright - FADE)
        if self.bright == self.sent_bright:
            return False
        # A command between two pieces of a page is fine: it doesn't move where the next dots go.
        self.flash_command[2] = self.bright
        if self.write(self.flash_command):
            self.sent_bright = self.bright
        return True
    # [end]
