"""The QR code phase: reading the code, checking that its link works, and drawing the screen."""
import math
import os
import threading
import time
import urllib.request

from luxeria.font import render_text

# QR code: every few backgrounds, displays with show_qr=True show it with a headline beside it.
# The other displays already start the next background, which then continues on all of them.
# The file is written by make_qr.sh; without a valid one there is no QR phase. If the link in it is not
# reachable when the phase starts, those displays keep animating too.
QR_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "qr_code.txt")
QR_AFTER = [3, 5, 8]     # show it after this many backgrounds, counted from the first one
QR_SECONDS = 15.0        # how long it is shown, including the fades (0 = off)
QR_FADE = 1.0            # seconds to blend in and out (0 = no fade)
QR_CHECK_INTERVAL = 60.0  # seconds between checks that the link is reachable
QR_CHECK_TIMEOUT = 5.0   # seconds to wait for an answer
QR_LEVEL = 160           # brightness of the lit pixels, 0-255; too bright blooms in cameras
QR_HEADLINE = ["try", "live", "announcement"]  # one word per line; words that are too wide scroll
QR_HEADLINE_SPEED = 12.0  # pixels per second; keep it a divisor of the frame rate
QR_MARGIN = 2            # columns right of the code
QR_QUIET = 3             # columns kept clear between headline and code
QR_INVERTED = False      # True: lit code on black, for displays with a dark surround


def load_qr(path=None):
    """Return (modules, link): rows of booleans (True = dark) and the link the code contains.

    Returns (None, None) if there is no file or it is not a valid 21x21 code followed by its link.
    """
    try:
        with open(path or QR_FILE, encoding="ascii") as f:
            *lines, link = f.read().splitlines() or [""]
        return parse_qr(lines), check_link(link)
    except FileNotFoundError:
        return None, None
    except (OSError, ValueError) as e:
        print(f"QR code disabled: {e}", flush=True)
        return None, None


def check_link(link):
    if not link.lower().startswith(("http://", "https://")):
        raise ValueError("the last line of the file is not a link")
    return link


def parse_qr(lines):
    """Turn qrencode's ASCII output (two characters per module) into rows of booleans."""
    size = 21
    lines = [line.ljust(2 * size) for line in lines]
    if len(lines) != size or any(len(line) != 2 * size for line in lines):
        raise ValueError(f"the code is not {size}x{size}")
    if any(line[::2] != line[1::2] or set(line) - set("# ") for line in lines):
        raise ValueError("the code has unexpected characters")
    modules = [[c == "#" for c in line[::2]] for line in lines]
    # The fixed parts every code has: three corner squares with a light border, and the timing lines.
    for top, left in ((0, 0), (0, size - 7), (size - 7, 0)):
        for y in range(max(0, top - 1), min(size, top + 8)):
            for x in range(max(0, left - 1), min(size, left + 8)):
                ring = max(abs(y - top - 3), abs(x - left - 3))
                if modules[y][x] != (ring in (0, 1, 3)):
                    raise ValueError("a corner square of the code is damaged")
    if any(modules[6][i] != (i % 2 == 0) or modules[i][6] != (i % 2 == 0) for i in range(8, size - 8)):
        raise ValueError("a timing line of the code is damaged")
    return modules


class LinkCheck:
    """Checks in the background whether a link, including where it redirects to, is reachable."""

    def __init__(self, link):
        self.link = link
        self.reachable = False  # until the first check succeeds

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        last = None
        while True:
            error = self.check()
            self.reachable = error is None
            status = error or "reachable"
            if status != last:  # log changes only
                print(f"QR link {self.link}: {status}", flush=True)
            last = status
            time.sleep(QR_CHECK_INTERVAL)

    def check(self):
        """Return None if the link works, otherwise what went wrong."""
        # Link shorteners reject Python's default user agent.
        request = urllib.request.Request(self.link, headers={"User-Agent": "Mozilla/5.0 (link check)"})
        try:
            with urllib.request.urlopen(request, timeout=QR_CHECK_TIMEOUT):
                return None  # error statuses such as 404 raise
        except Exception as e:  # whatever goes wrong, the link is not usable
            return f"not reachable, hiding the QR code ({e})"


class QrScreen:
    """The QR code at one pixel per module on the right, the headline to its left."""

    def __init__(self, modules, rows, cols, fps):
        self.fps = fps
        size = len(modules)
        if size > min(rows, cols) or any(len(row) != size for row in modules):
            raise ValueError(f"QR code ({size} modules) is malformed or does not fit {rows}x{cols}")
        lit, off = (QR_LEVEL,) * 3, (0, 0, 0)
        self.ink, paper = (lit, off) if QR_INVERTED else (off, lit)
        self.base = [[paper] * cols for _ in range(rows)]
        top, left = (rows - size) // 2, cols - size - QR_MARGIN
        for y, row in enumerate(modules):
            for x, is_dark in enumerate(row):
                if is_dark:
                    self.base[top + y][left + x] = self.ink
        self.text_left, self.text_width = 1, left - QR_QUIET - 1
        self.words = [render_text(word, 1)[:-1] for word in QR_HEADLINE[:(rows + 1) // 8]]  # those that fit, without trailing gap
        self.text_top = (rows - (8 * len(self.words) - 1)) // 2

    def render(self, into):
        """Frame at `into` seconds after the start of the QR phase."""
        frame = [list(row) for row in self.base]
        step = math.floor(round(into * self.fps) * QR_HEADLINE_SPEED / self.fps)
        for line, columns in enumerate(self.words):
            if len(columns) <= self.text_width:
                shift = (self.text_width - len(columns)) // 2
            else:  # enter from the right, leave to the left, repeat
                shift = self.text_width - step % (self.text_width + len(columns))
            for i, column in enumerate(columns):
                if 0 <= shift + i < self.text_width:
                    for y, on in enumerate(column):
                        if on:
                            frame[self.text_top + 8 * line + y][self.text_left + shift + i] = self.ink
        return frame
