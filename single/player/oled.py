# Techno:bit single: a screen for the player (optional)
#
# Put this file on the micro:bit beside main.py and song.bin, with a 128x64 SSD1306 OLED screen on the I2C pins
# (VCC -> 3V, GND -> 0V, SCL -> pin 19, SDA -> pin 20), and the screen shows the song as it plays. Without this
# file, or without a screen, the song plays just the same.
#
# The screen: the two-colour kind is yellow for its top 16 rows and blue below.
#   - The yellow strip: the song's title, and where the song is: its place in the order list and the pattern.
#   - The blue part: the TRACKER VIEW, 6 rows of the pattern with the playing row lit up, scrolling as it plays.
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

WIDTH = 128
PAGES = 8
PIECE = 32           # bytes sent at a time: the board test's size
GIVE_UP = 20         # sends that fail one after another before the screen is left alone (a loose wire?)

# The letters: 5 columns of 8 dots for each character from " " to "~". Each byte is one column, the top dot in
# its lowest bit. The classic "glcdfont", as in Tinkertanker's MakeCode OLED extension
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
    b"\x00\x03\x07\x08\x00\x20\x54\x54\x78\x40\x7f\x28\x44\x44\x38\x38\x44\x44\x44\x28\x38\x44\x44\x28\x7f\x38\x54\x54\x54\x18\x00\x08\x7e\x09\x02\x18\xa4\xa4\x9c\x78"
    b"\x7f\x08\x04\x04\x78\x00\x44\x7d\x40\x00\x20\x40\x40\x3d\x00\x7f\x10\x28\x44\x00\x00\x41\x7f\x40\x00\x7c\x04\x78\x04\x78\x7c\x08\x04\x04\x78\x38\x44\x44\x44\x38"
    b"\xfc\x18\x24\x24\x18\x18\x24\x24\x18\xfc\x7c\x08\x04\x04\x08\x48\x54\x54\x54\x24\x04\x04\x3f\x44\x24\x3c\x40\x40\x20\x7c\x1c\x20\x40\x20\x1c\x3c\x40\x30\x40\x3c"
    b"\x44\x28\x10\x28\x44\x4c\x90\x90\x90\x7c\x44\x64\x54\x4c\x44\x00\x08\x36\x41\x00\x00\x00\x77\x00\x00\x00\x41\x36\x08\x00\x02\x01\x02\x04\x02"
)

# The same letters ready to use: 6 columns each (the 5, then a gap), and a lit-up copy (dark letters on a lit
# bar), made once here. A line of text is then joined from them in one go (fast), not dot by dot.
LETTERS = bytearray(95 * 6)
for i in range(95):
    for k in range(5):
        LETTERS[i * 6 + k] = FONT[i * 5 + k]
LIT_LETTERS = bytearray(95 * 6)
for i in range(95 * 6):
    LIT_LETTERS[i] = LETTERS[i] ^ 0xFF
LETTERS = bytes(LETTERS)
LIT_LETTERS = bytes(LIT_LETTERS)

# Things a picture needs, made once here and used again and again. Python makes a new object for every piece
# of text, list or bytes; they pile up, and then MicroPython stops to clear them away (about 4 ms, and the
# sound can't interrupt it). So drawing a picture makes as little new as it can.
PAD = (b"\x00" * 10, b"\xff" * 10)  # the 10 columns before and after a row: plain, lit
DIGITS = ([LETTERS[(48 - 32 + d) * 6:(48 - 32 + d) * 6 + 6] for d in range(10)],
          [LIT_LETTERS[(48 - 32 + d) * 6:(48 - 32 + d) * 6 + 6] for d in range(10)])
GO_TO_PAGE = [bytes((0x00, 0x21, 0, WIDTH - 1, 0x22, p, p)) for p in range(PAGES)]  # columns 0-127, page p

NOTE_NAMES = "C-C#D-D#E-F-F#G-G#A-A#B-"

# How main.py's song.bin packs a cell (see docs/song_format.md): a byte of flags, then the parts it has.
HAS_NOTE = 1
HAS_INSTRUMENT = 2
HAS_VOLUME = 4
HAS_EFFECT = 8
STOP = 97            # the note code for "===" (stop)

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


def start(song, patterns, song_data, now, voice_note, voice_level):
    # Called by main.py before the song starts. Returns the screen, or None if no screen answers (then the
    # song plays without one).
    try:
        i2c.init(freq=400000, scl=pin19, sda=pin20)  # fast I2C; only pins 19 and 20 work for it
        found = i2c.scan()
    except OSError:
        return None
    for address in (0x3C, 0x3D):  # the two addresses these screens use
        if address in found:
            return Screen(address, song, patterns, song_data, now)
    print("No screen found (oled.py is here, but no screen answered): playing without one")
    return None


class Screen:
    def __init__(self, address, song, patterns, song_data, now):
        self.address = address
        self.song = song
        self.patterns = patterns
        self.data = song_data
        self.now = now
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
        self.row_seen = -1             # now[3] when the picture was last drawn
        self.place_seen = -1           # the order list position shown in the yellow strip
        self.rows_of = -1              # the pattern whose rows' places are in self.row_starts
        self.rows = 0                  # how many rows it has
        self.row_starts = [0] * 64     # where each row starts (more places if a pattern has more rows)
        self.words = ([None] * 98, [None] * 98)  # each note's dots, plain and lit, drawn once (see word())
        self.codes = [0, 0, 0, 0]      # a row's 4 note codes (see notes())
        self.parts = [b"\x40", b"", b"", b"", b"", b"", b"", b"", b""]  # a row's pieces (see row_page())
        self.kept_rows = [-1] * 6      # the rows on the screen, and their plain pages (see draw())
        self.kept_pages = [None] * 6
        self.next_rows = [-1] * 6
        self.next_pages = [None] * 6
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
        parts = [b"\x40", blank * x]
        for ch in words:
            c = ord(ch) - 32
            if c < 0 or c > 94:
                c = 31  # "?" for letters the font doesn't have
            parts.append(letters[c * 6:c * 6 + 6])
        page = b"".join(parts)
        if len(page) < WIDTH + 1:
            page = page + blank * (WIDTH + 1 - len(page))
        return page[:WIDTH + 1]  # bytes: join only takes bytes, so pieces stay bytes; a page is made a bytearray

    def put(self, p, page):
        # Page p of the picture is now this one: it's sent when it's its turn.
        self.pages[p] = page
        self.views[p] = memoryview(page)
        self.changed[p] = True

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

    def draw(self):
        # A new picture: the yellow strip's place (if it moved on) and the tracker view.
        now = self.now
        position, number, row = now[0], now[1], now[2]
        if position != self.place_seen:
            self.place_seen = position
            self.put(1, bytearray(self.line("pos {:02d}/{:02d}  pat {:02d}".format(position, len(self.song["order"]), number), 4)))
        if number != self.rows_of:
            self.find_rows(number)
            for k in range(6):
                self.kept_rows[k] = -1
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

    # --- Each step ---

    def step(self):
        # main.py calls this over and over while the song plays. One small thing each time.
        if self.misses >= GIVE_UP:
            time.sleep_ms(20)  # the screen stopped answering: leave it, and let the song play on
            return
        if self.sending < 0 and self.now[3] != self.row_seen and not any(self.changed):
            # A new row, and the last picture is all sent: draw the next. (In a fast song, rows that come
            # while a picture is still being sent are skipped: the screen shows the newest row it can.)
            self.row_seen = self.now[3]
            self.draw()
            return
        if not self.send():
            time.sleep_ms(1)  # nothing to do: wait a moment
