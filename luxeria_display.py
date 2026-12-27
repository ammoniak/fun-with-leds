"""Stream "Luxeria" animations to the LED displays over UDP.

Each display gets one packet per frame: rows x cols x 3 bytes (R, G, B),
sent row by row, pixel by pixel. All displays are driven from one loop with the
same clock, so their backgrounds (rainbow, aurora, matrix rain) switch together
every BACKGROUND_INTERVAL seconds. The schedule follows the wall clock, so it
stays in step across restarts.
"""
import colorsys
import math
import os
import random
import socket
import threading
import time
import urllib.request

# ring=True: the pixels wrap around (round display), so noise and text wrap seamlessly.
# text_scale: each font pixel becomes text_scale x text_scale display pixels.
# black_edge: lit pixels glow into unlit ones, so black letters look thinner than white ones of the same
# shape. To even that out, background pixels touching a black letter are multiplied by this
# (0 = black, heaviest letters; 1 = unchanged). Too low fills in the small letters of the round display.
DISPLAYS = [
    dict(name="round", host="151.218.14.87", port=54321, rows=9, cols=110, ring=True, text_scale=1, black_edge=0.6, show_qr=False),
    dict(name="square", host="151.218.14.75", port=54321, rows=24, cols=48, ring=False, text_scale=2, black_edge=0.35, show_qr=True),
]
MAX_FPS = 30

TEXT = "Luxeria"
TEXT_COLORS = [(255, 255, 255), (0, 0, 0)]  # one copy per color, spread evenly along the scroll
# Font pixels per second (sign sets direction). Keep SCROLL_SPEED * text_scale a divisor of
# MAX_FPS (e.g. 15 at 30 fps: one step every 2 frames), otherwise the steps come unevenly.
SCROLL_SPEED = -15.0
TEXT_GAP = 12            # flat displays: font pixels between the end of one copy and the next
BACKGROUND_LEVEL = 0.6   # middle ground so both white and black text stand out
# Background level right behind a copy, per text color; colors not listed use BACKGROUND_LEVEL.
TEXT_BACKGROUND = {(255, 255, 255): 0.3, (0, 0, 0): 0.9}
TEXT_BACKGROUND_FADE = 6  # font pixels over which that level blends back into BACKGROUND_LEVEL
NOISE_SPEED = 0.08       # how fast the noise field evolves
HUE_DRIFT = 0.015        # full hue cycles per second
BACKGROUND_INTERVAL = 30.0  # seconds each background is shown before switching to the next
BACKGROUND_CROSSFADE = 3.0  # seconds to blend from one background into the next

# Aurora colors, blended along the noise: deep blue, teal, green, cyan, violet.
AURORA_PALETTE = [(10, 30, 120), (0, 140, 140), (40, 220, 90), (0, 180, 255), (140, 40, 220)]

# Matrix rain: one falling drop per column, each with its own speed, trail and gap.
MATRIX_SPEED = (3.0, 9.0)    # rows per second, min/max
MATRIX_TRAIL = (3, 8)        # trail length in rows, min/max
MATRIX_GAP = (2, 14)         # empty rows between drops in the same column, min/max
MATRIX_HEAD = (170, 255, 170)  # bright, nearly white leading pixel
MATRIX_TRAIL_COLOR = (0, 230, 60)
MATRIX_BASE = (0, 14, 4)     # faint glow behind the rain

# QR code: once every background has been shown, displays with show_qr=True show it with a headline
# beside it. The other displays keep animating, and then the backgrounds start over on all of them.
# The file is written by make_qr.sh; without a valid one there is no QR phase. If the link in it is not
# reachable when the phase starts, those displays keep animating too.
QR_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qr_code.txt")
QR_SECONDS = 15.0        # how long it is shown, including the fades (0 = off)
QR_FADE = 1.0            # seconds to blend in and out (0 = no fade)
QR_CHECK_INTERVAL = 60.0  # seconds between checks that the link is reachable
QR_CHECK_TIMEOUT = 5.0   # seconds to wait for an answer
QR_LEVEL = 160           # brightness of the lit pixels, 0-255; too bright blooms in cameras
QR_HEADLINE = ["try", "live", "announcement"]  # one word per line; words that are too wide scroll
QR_HEADLINE_SPEED = 15.0  # pixels per second; keep it a divisor of MAX_FPS
QR_MARGIN = 2            # columns right of the code
QR_QUIET = 3             # columns kept clear between headline and code
QR_INVERTED = False      # True: lit code on black, for displays with a dark surround

# 5x7 glyphs, one string per row, '#' = lit.
FONT = {
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####"],
    "c": [".....", ".....", ".###.", "#....", "#....", "#...#", ".###."],
    "l": ["##.", ".#.", ".#.", ".#.", ".#.", ".#.", "###"],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    "n": [".....", ".....", "#.##.", "##..#", "#...#", "#...#", "#...#"],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    "t": [".#...", ".#...", "###..", ".#...", ".#...", ".#..#", "..##."],
    "v": [".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "y": [".....", ".....", "#...#", "#...#", ".####", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}

EPOCH = 1767225600  # 2026-01-01 UTC; keeps the clock-based time values small


def render_text(text, scale):
    """Return the text as a list of columns, each a list of booleans (7 * scale tall)."""
    columns = []
    for ch in text:
        glyph = FONT[ch] if ch in FONT else FONT[" "]
        for x in range(len(glyph[0])):
            column = [glyph[y // scale][x] == "#" for y in range(7 * scale)]
            columns.extend([column] * scale)
        columns.extend([[False] * (7 * scale)] * scale)  # letter spacing
    return columns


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


QR_CODE, QR_LINK = load_qr()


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


LINK_CHECK = LinkCheck(QR_LINK)


class QrScreen:
    """The QR code at one pixel per module on the right, the headline to its left."""

    def __init__(self, modules, rows, cols):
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
        step = math.floor(round(into * MAX_FPS) * QR_HEADLINE_SPEED / MAX_FPS)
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


class Perlin3D:
    """Classic improved Perlin noise, output roughly in [-1, 1]."""

    def __init__(self, seed=None):
        p = list(range(256))
        random.Random(seed).shuffle(p)
        self.p = p + p

    @staticmethod
    def _fade(t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    @staticmethod
    def _grad(h, x, y, z):
        h &= 15
        u = x if h < 8 else y
        v = y if h < 4 else (x if h in (12, 14) else z)
        return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

    def noise(self, x, y, z):
        p = self.p
        xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
        x, y, z = x - xi, y - yi, z - zi
        xi, yi, zi = xi & 255, yi & 255, zi & 255
        u, v, w = self._fade(x), self._fade(y), self._fade(z)
        a = p[xi] + yi
        aa, ab = p[a] + zi, p[a + 1] + zi
        b = p[xi + 1] + yi
        ba, bb = p[b] + zi, p[b + 1] + zi
        g = self._grad
        lerp = lambda t, a, b: a + t * (b - a)
        return lerp(w,
                    lerp(v, lerp(u, g(p[aa], x, y, z), g(p[ba], x - 1, y, z)),
                            lerp(u, g(p[ab], x, y - 1, z), g(p[bb], x - 1, y - 1, z))),
                    lerp(v, lerp(u, g(p[aa + 1], x, y, z - 1), g(p[ba + 1], x - 1, y, z - 1)),
                            lerp(u, g(p[ab + 1], x, y - 1, z - 1), g(p[bb + 1], x - 1, y - 1, z - 1))))


PERLIN = Perlin3D(seed=7)


class Display:
    """Geometry and text layout of one display."""

    RING_RADIUS = 1.6   # noise-space radius of the round display
    FLAT_SCALE = 0.09   # noise-space units per pixel on a flat display (similar detail as the ring)

    def __init__(self, name, host, port, rows, cols, ring, text_scale, black_edge=1.0, show_qr=False):
        self.name, self.addr = name, (host, port)
        self.rows, self.cols, self.ring = rows, cols, ring
        # Noise coordinates per pixel: (nx, ny) plus a per-row offset along z.
        if ring:
            circle = [(math.cos(2 * math.pi * x / cols) * self.RING_RADIUS,
                       math.sin(2 * math.pi * x / cols) * self.RING_RADIUS) for x in range(cols)]
            self.coords = [circle for _ in range(rows)]
            self.row_z = [y * 0.12 for y in range(rows)]
            self.hue_pos = [[x / cols for x in range(cols)] for _ in range(rows)]
        else:
            s = self.FLAT_SCALE
            self.coords = [[(x * s, y * s) for x in range(cols)] for y in range(rows)]
            self.row_z = [0.0] * rows
            self.hue_pos = [[0.7 * x / cols + 0.3 * y / rows for x in range(cols)] for y in range(rows)]
        # Text: copies laid out along a looping strip; screen column x shows strip position x.
        self.text_scale, self.black_edge = text_scale, black_edge
        self.text_columns = render_text(TEXT, text_scale)
        self.text_top = (rows - 7 * text_scale) // 2
        # Background pixels directly beside a letter pixel, as (column, row) relative to the text.
        lit = {(i, y) for i, column in enumerate(self.text_columns) for y, on in enumerate(column) if on}
        beside = {(i + dx, y + dy) for i, y in lit for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))} - lit
        self.text_edge = [(i, y) for i, y in sorted(beside) if 0 <= self.text_top + y < rows]
        width = len(self.text_columns)
        self.strip = cols if ring else len(TEXT_COLORS) * (width + TEXT_GAP * text_scale)
        self.matrix_drops = self._make_matrix_drops()
        self.qr_screen = QrScreen(QR_CODE, rows, cols) if show_qr and QR_CODE else None
        self.qr_cycle, self.qr_visible = None, False

    def show_qr_now(self, t):
        """Whether to show the code in this QR phase; decided once, when the phase starts."""
        cycle = t // (BACKGROUND_INTERVAL * len(BACKGROUNDS) + QR_SECONDS)
        if cycle != self.qr_cycle:
            self.qr_cycle, self.qr_visible = cycle, LINK_CHECK.reachable
        return self.qr_visible

    def _make_matrix_drops(self, seed=42):
        rnd = random.Random(seed)
        drops = []
        for _ in range(self.cols):
            trail = rnd.randint(*MATRIX_TRAIL)
            cycle = self.rows + trail + rnd.randint(*MATRIX_GAP)
            drops.append((rnd.uniform(*MATRIX_SPEED), rnd.uniform(0, cycle), trail, cycle))
        return drops

    def text_starts(self, t):
        """Strip position of each text copy's first column, paired with its color."""
        # Position from the frame number, not the exact time, so every frame steps evenly.
        frame = round(t * MAX_FPS)
        offset = math.floor(frame * SCROLL_SPEED * self.text_scale / MAX_FPS)
        return [(offset + copy * self.strip // len(TEXT_COLORS), color)
                for copy, color in enumerate(TEXT_COLORS)]

    def column_levels(self, t):
        """Background brightness per column, darker/lighter behind copies listed in TEXT_BACKGROUND."""
        levels = [BACKGROUND_LEVEL] * self.cols
        width, strip = len(self.text_columns), self.strip
        fade = TEXT_BACKGROUND_FADE * self.text_scale
        for start, color in self.text_starts(t):
            target = TEXT_BACKGROUND.get(color)
            if target is None:
                continue
            for x in range(self.cols):
                # distance along the looping strip from column x to the copy's span
                d = (x - start) % strip
                dist = 0 if d < width else min(d - width + 1, strip - d)
                if dist <= fade:
                    k = dist / (fade + 1)
                    k = k * k * (3 - 2 * k)  # smoothstep
                    levels[x] = target + (levels[x] - target) * k
        return levels

    def draw_text(self, frame, t):
        """Overlay each text copy; columns that scroll off the screen wrap via the strip."""
        for start, color in self.text_starts(t):
            if color == (0, 0, 0) and self.black_edge != 1.0:
                for i, y in self.text_edge:
                    x = (start + i) % self.strip
                    if x < self.cols:
                        row = frame[self.text_top + y]
                        row[x] = tuple(int(c * self.black_edge) for c in row[x])
            for i, column in enumerate(self.text_columns):
                x = (start + i) % self.strip
                if x >= self.cols:
                    continue
                for y, lit in enumerate(column):
                    if lit:
                        frame[self.text_top + y][x] = color


def rainbow_background(d, t, levels):
    """Rainbow whose hue is warped by slowly evolving Perlin noise."""
    frame = []
    drift = t * HUE_DRIFT
    for y in range(d.rows):
        z = t * NOISE_SPEED + d.row_z[y]
        coords, hue_pos = d.coords[y], d.hue_pos[y]
        row = []
        for x in range(d.cols):
            cx, cy = coords[x]
            n = PERLIN.noise(cx, cy, z)
            hue = (hue_pos[x] + drift + n * 0.6) % 1.0
            value = levels[x] * (0.75 + 0.25 * PERLIN.noise(cx + 9.1, cy + 3.7, z * 1.3))
            r, g, b = colorsys.hsv_to_rgb(hue, 1.0, value)
            row.append((int(r * 255), int(g * 255), int(b * 255)))
        frame.append(row)
    return frame


def palette_color(palette, pos):
    """Blend between palette entries, pos in [0, 1] (wraps around)."""
    pos = (pos % 1.0) * len(palette)
    i = int(pos)
    k = pos - i
    a, b = palette[i % len(palette)], palette[(i + 1) % len(palette)]
    return tuple(a[c] + (b[c] - a[c]) * k for c in range(3))


def aurora_background(d, t, levels):
    """Flowing green/blue/violet bands with soft darker gaps, like northern lights."""
    frame = []
    for y in range(d.rows):
        z = t * NOISE_SPEED * 0.7 + d.row_z[y] * 0.66
        coords = d.coords[y]
        row = []
        for x in range(d.cols):
            cx, cy = coords[x]
            pos = 0.5 + 0.8 * PERLIN.noise(cx * 0.8, cy * 0.8, z)
            glow = 0.5 + 0.5 * PERLIN.noise(cx * 1.5 + 4.2, cy * 1.5 - 2.6, z * 1.6 + d.row_z[y] * 0.8)
            glow = 0.3 + 0.7 * glow * glow
            scale = levels[x] / 0.6 * glow  # levels are tuned around BACKGROUND_LEVEL 0.6
            r, g, b = palette_color(AURORA_PALETTE, pos)
            row.append((min(255, int(r * scale)), min(255, int(g * scale)), min(255, int(b * scale))))
        frame.append(row)
    return frame


def matrix_background(d, t, levels):
    """Black/green 'digital rain': bright heads falling down each column with fading trails."""
    frame = [[None] * d.cols for _ in range(d.rows)]
    twinkle_step = int(t * 6)
    for x, (speed, phase, trail, cycle) in enumerate(d.matrix_drops):
        head = (t * speed + phase) % cycle  # head row, may be below the display while the trail leaves
        scale = levels[x] / 0.6
        for y in range(d.rows):
            r, g, b = MATRIX_BASE
            dist = head - y  # how far this pixel is behind the head
            if 0 <= dist < 1:
                k = 1 - dist
                hr, hg, hb = MATRIX_HEAD
                tr, tg, tb = MATRIX_TRAIL_COLOR
                r, g, b = tr + (hr - tr) * k, tg + (hg - tg) * k, tb + (hb - tb) * k
            elif 1 <= dist <= trail:
                k = (1 - (dist - 1) / trail) ** 1.6
                tr, tg, tb = MATRIX_TRAIL_COLOR
                r, g, b = max(r, tr * k), max(g, tg * k), max(b, tb * k)
            elif (x * 7919 + y * 104729 + twinkle_step * 1299709) % 211 == 0:
                r, g, b = 0, 70, 20  # stray flickering "glyph"
            frame[y][x] = (min(255, int(r * scale)), min(255, int(g * scale)), min(255, int(b * scale)))
    return frame


BACKGROUNDS = [rainbow_background, aurora_background, matrix_background]


def blend(old, new, k):
    """Smoothly mix two frames, k from 0 (old) to 1 (new)."""
    k = k * k * (3 - 2 * k)  # smoothstep
    return [[tuple(int(a + (b - a) * k) for a, b in zip(po, pn)) for po, pn in zip(ro, rn)]
            for ro, rn in zip(old, new)]


def schedule(t):
    """Return (slot, seconds into it). Slots are the backgrounds in order, then the QR phase if any."""
    animations = BACKGROUND_INTERVAL * len(BACKGROUNDS)
    pos = t % (animations + (QR_SECONDS if QR_CODE else 0))
    slot = min(int(pos // BACKGROUND_INTERVAL), len(BACKGROUNDS))
    return slot, pos - slot * BACKGROUND_INTERVAL


def background(d, t):
    """Current background; switches every BACKGROUND_INTERVAL with a crossfade."""
    levels = d.column_levels(t)
    slot, into = schedule(t)
    # The first background already starts during the QR phase, so it needs no crossfade after it.
    current = BACKGROUNDS[slot % len(BACKGROUNDS)]
    already_running = slot == 0 and QR_CODE and QR_SECONDS >= BACKGROUND_CROSSFADE
    if into >= BACKGROUND_CROSSFADE or len(BACKGROUNDS) == 1 or already_running:
        return current(d, t, levels)
    previous = BACKGROUNDS[(slot - 1) % len(BACKGROUNDS)]
    return blend(previous(d, t, levels), current(d, t, levels), into / BACKGROUND_CROSSFADE)


def render(d, t):
    slot, into = schedule(t)
    qr = 0.0
    if d.qr_screen and slot == len(BACKGROUNDS) and d.show_qr_now(t):
        qr = min(1.0, into / QR_FADE, (QR_SECONDS - into) / QR_FADE) if QR_FADE > 0 else 1.0
        if qr >= 1.0:
            return d.qr_screen.render(into)
    frame = background(d, t)
    d.draw_text(frame, t)
    return blend(frame, d.qr_screen.render(into), qr) if qr > 0 else frame


def send_frame(sock, d, frame):
    """frame: list of rows, each a list of (r, g, b) tuples of 0-255 ints."""
    data = bytearray()
    for row in frame:
        for r, g, b in row:
            data += bytes((r, g, b))
    sock.sendto(data, d.addr)


def main():
    displays = [Display(**cfg) for cfg in DISPLAYS]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # Frames sit on a fixed 1/MAX_FPS grid of wall-clock time, so animations step evenly
    # and all displays (and restarts) share the same schedule.
    frame_no = math.ceil((time.time() - EPOCH) * MAX_FPS)
    if any(d.qr_screen for d in displays):
        LINK_CHECK.start()
    last_error = {}  # display name -> time of the last logged send error
    try:
        while True:
            t = frame_no / MAX_FPS  # shared by all displays, so they switch backgrounds together
            for d in displays:
                try:
                    send_frame(sock, d, render(d, t))
                except OSError as e:  # e.g. one display unreachable; keep driving the others
                    if t - last_error.get(d.name, -1e9) > 60:
                        print(f"{d.name}: {e}", flush=True)
                        last_error[d.name] = t
            frame_no += 1
            delay = frame_no / MAX_FPS - (time.time() - EPOCH)
            if delay > 0:
                time.sleep(delay)
            elif delay < -1.0 / MAX_FPS:
                # more than a frame behind: skip ahead rather than bursting to catch up
                frame_no = math.ceil((time.time() - EPOCH) * MAX_FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sock.close()


if __name__ == "__main__":
    main()
