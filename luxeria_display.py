"""Stream "Luxeria" animations to the LED displays over UDP.

Each display gets one packet per frame: rows x cols x 3 bytes (R, G, B),
sent row by row, pixel by pixel. All displays are driven from one loop with the
same clock, so their backgrounds (rainbow, aurora, matrix rain, station sign,
Blinkenlights, unicorn, Fairydust launch) switch together every BACKGROUND_INTERVAL
seconds. The schedule follows the wall clock, so it stays in step across restarts.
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
# black_widen: pixels added to the right of every black stroke. While the text scrolls, the eye blends
# successive frames, which makes light strokes wider and dark ones narrower by the pixels moved per frame.
DISPLAYS = [
    dict(name="round", host="151.218.14.87", port=54321, rows=9, cols=110, ring=True, text_scale=1, show_qr=False),
    dict(name="square", host="151.218.14.75", port=54321, rows=24, cols=48, ring=False, text_scale=2, black_widen=1, show_qr=True),
]
MAX_FPS = 24

TEXT = "Luxeria"
TEXT_COLORS = [(255, 255, 255), (0, 0, 0)]  # one copy per color, spread evenly along the scroll
TEXT_SHIFT = [0, -1]     # display pixels to move each copy from its even spacing; negative = left
# Font pixels per second (sign sets direction). Keep SCROLL_SPEED * text_scale a divisor of
# MAX_FPS (e.g. 12 at 24 fps: one step every 2 frames), otherwise the steps come unevenly.
SCROLL_SPEED = -12.0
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

# Transalpin: a Swiss station sign, red with an icon on the left and the name on blue.
# The icon is the left half of the SBB logo, turning into the CCC's Chaosknoten.
# It stands still for SIGN_HOLD seconds, then scrolls at the speed of the text.
SIGN_RED, SIGN_BLUE, SIGN_WHITE = (205, 0, 10), (8, 20, 125), (255, 255, 255)
SIGN_HOLD = 3.0
SIGN_NAME = [
    "###########.................................................###.............###...........",
    "###########.................................................###.............###...........",
    "###########.................................................###...........................",
    "....###.....###.##...#####...###.####....######.....#####...###..###.###....###..###.####.",
    "....###.....######..#######..#########..########...#######..###..########...###..#########",
    "....###.....####...##...###..####..###..###..###..##...###..###..####.####..###..####..###",
    "....###.....###........####..###...###..####..........####..###..###...###..###..###...###",
    "....###.....###......######..###...###...#####......######..###..###...###..###..###...###",
    "....###.....###.....###.###..###...###....#####....###.###..###..###...###..###..###...###",
    "....###.....###....###..###..###...###......####..###..###..###..###...###..###..###...###",
    "....###.....###....###..###..###...###..###..###..###..###..###..####.####..###..###...###",
    "....###.....###....########..###...###..########..########..###..########...###..###...###",
    "....###.....###.....####.###.###...###...######....####.###.###..###.###....###..###...###",
    ".................................................................###......................",
    ".................................................................###......................",
    ".................................................................###......................",
    ".................................................................###......................",
]
SIGN_ICON = [
    "......####..###.............",
    ".....####...###.............",
    "....####....###...#.#.......",
    "...####.....###....#.#.#....",
    "..####......###...###.##....",
    ".########################...",
    "######################.##...",
    ".####################.###...",
    "..####......###.....###.#...",
    "...####.....###......#.##...",
    "....####....###.......###...",
    ".....####...###.......#.##..",
    "......####..###......##..###",
    ".....................#.#.#..",
    "....................#..#.#..",
    "....................#.#..#..",
    "......................#.#...",
    "...................##.#.....",
    "......................#.....",
    ".......................#....",
]
# for displays with few rows
SIGN_NAME_SMALL = [
    "#####...........................#........#......",
    "..#.............................#...............",
    "..#....##..###..###...###..###..#..###...#..###.",
    "..#....#.....#..#..#.#.......#..#..#..#..#..#..#",
    "..#....#...###..#..#..##...###..#..#..#..#..#..#",
    "..#....#..#..#..#..#....#.#..#..#..#..#..#..#..#",
    "..#....#..####..#..#.###..####..#..###...#..#..#",
    "...................................#............",
    "...................................#............",
]
SIGN_ICON_SMALL = [
    "..##.#.......",
    ".##..#..#.#..",
    "##...#...##..",
    "###########..",
    "##...#...##..",
    ".##..#...#.#.",
    "..##.#..#..#.",
]

# Blinkenlights: windows of a building used as big pixels, showing one pattern after another.
WINDOW_PATTERN_SECONDS = 7.5
WINDOW_LIT = (255, 165, 50)
WINDOW_BLUISH = (190, 205, 255)  # a few windows, while no picture is shown
WINDOW_DARK = (14, 18, 46)
WINDOW_WALL = (26, 16, 20)
HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
HEART_SMALL = ["#.#", "###", ".#."]

# Unicorn: turns green, then pukes a rainbow; repeats every UNICORN_PERIOD seconds.
UNICORN_PERIOD = 7.5
UNICORN_QUEASY = 1.5         # seconds before the rainbow comes
UNICORN_PUKE = 4.8           # seconds it keeps coming
RAINBOW = [(255, 0, 20), (255, 110, 0), (255, 225, 0), (0, 210, 40), (0, 90, 255), (150, 0, 230)]
DAY_TOP, DAY_BOTTOM, CLOUD = (10, 50, 160), (40, 95, 190), (110, 130, 175)
QUEASY = (110, 200, 60)
UNICORN_COLORS = {"W": (245, 240, 250), "S": (190, 180, 205), "Y": (255, 190, 0), "K": (25, 10, 40), "P": (255, 130, 170),
                  "T": (150, 0, 40), "1": (255, 60, 160), "2": (190, 70, 240), "3": (70, 120, 255), "4": (40, 210, 220)}
UNICORN = ["..............Y.....",
           ".............YY.....",
           ".....W......YY......",
           "....WPW....YY.......",
           "..11WPWW..YY........",
           ".112WWWWWWWW........",
           "1122WWWWWWWWW.......",
           "1223WWWWWKKWWW......",
           "1233WWWWWKKWWWWW....",
           "2233WWWWWWWWWWWWWW..",
           "2334WWWWWWWWWWWWWKW.",
           "3344WWWPPWWWWWWWWWW.",
           "3441WWWPPWWWWWWWWW..",
           "4411WWWWWWWWWTTTTT..",
           "4112WWWWWWWWTTTTT...",
           "1122SWWWWWWWWWWWS...",
           "1223SWWWWWWSSSSS....",
           "2233SWWWWWWS........",
           "2334SWWWWWS.........",
           "3344SWWWWWS.........",
           "3441SWWWWWS.........",
           "4411SWWWWWWS........",
           "4112SWWWWWWS........",
           "1122SWWWWWWWS......."]
UNICORN_SMALL = ["..........Y..",
                 "...W.....Y...",
                 ".1WWW...Y....",
                 "12WWWWWW.....",
                 "23WWWKWWWW...",
                 "34WWWWWWWWW..",
                 "41WPPWWWTTT..",
                 "12WWWWWTTT...",
                 "23SWWWSSSS..."]

# Fairydust launch, times in seconds after the background starts.
IGNITION = 5.0
LIFTOFF = 7.5
ROCKET_LEAVES = 26.0         # the rocket leaves the flat display at the top
SKY_TOP, SKY_BOTTOM = (5, 6, 26), (34, 12, 56)
SKY_BEHIND_BLACK = (56, 34, 98)  # lighter sky behind black text
STAR, GROUND, SMOKE = (235, 235, 255), (45, 40, 50), (170, 165, 180)
FLAME = [(255, 250, 200), (255, 160, 20), (220, 40, 0)]  # nozzle to tip
GLITTER = [(255, 60, 170), (60, 220, 255), (255, 210, 60), (190, 110, 255)]
ROCKET_COLORS = {"W": (225, 228, 238), "G": (150, 155, 172), "R": (225, 25, 40), "B": (40, 140, 255), "D": (70, 70, 80)}
ROCKET = ["....W....",
          "...WWG...",
          "...WWG...",
          "..WWWGG..",
          "..WBBWG..",
          "..WBBWG..",
          "..WWWGG..",
          "..WWWGG..",
          "..WWWGG..",
          "..WWWGG..",
          ".RWWWGGR.",
          "RRWWWGGRR",
          "RR.WWG.RR",
          "R..DDD..R"]
ROCKET_SIDE = ["RR...........",
               "RRRR.........",
               ".WWWWWWWWWW..",
               "DWWWWWWWBBWWW",
               ".GGGGGGGGGG..",
               "RRRR.........",
               "RR..........."]

# QR code: every few backgrounds, displays with show_qr=True show it with a headline beside it.
# The other displays already start the next background, which then continues on all of them.
# The file is written by make_qr.sh; without a valid one there is no QR phase. If the link in it is not
# reachable when the phase starts, those displays keep animating too.
QR_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "qr_code.txt")
QR_AFTER = [3, 5, 7]     # show it after this many backgrounds, counted from the first one
QR_SECONDS = 15.0        # how long it is shown, including the fades (0 = off)
QR_FADE = 1.0            # seconds to blend in and out (0 = no fade)
QR_CHECK_INTERVAL = 60.0  # seconds between checks that the link is reachable
QR_CHECK_TIMEOUT = 5.0   # seconds to wait for an answer
QR_LEVEL = 160           # brightness of the lit pixels, 0-255; too bright blooms in cameras
QR_HEADLINE = ["try", "live", "announcement"]  # one word per line; words that are too wide scroll
QR_HEADLINE_SPEED = 12.0  # pixels per second; keep it a divisor of MAX_FPS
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

    def __init__(self, name, host, port, rows, cols, ring, text_scale, black_widen=0, show_qr=False):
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
        self.text_scale = text_scale
        self.text_columns = render_text(TEXT, text_scale)
        self.black_columns = [[any(lit) for lit in zip(*self.text_columns[max(0, i - black_widen):i + 1])]
                              for i in range(len(self.text_columns))]
        self.text_top = (rows - 7 * text_scale) // 2
        width = len(self.text_columns)
        self.strip = cols if ring else len(TEXT_COLORS) * (width + TEXT_GAP * text_scale)
        self.matrix_drops = self._make_matrix_drops()
        self.qr_screen = QrScreen(QR_CODE, rows, cols) if show_qr and QR_CODE else None
        self.sign = station_sign(self)
        self.qr_phase, self.qr_visible = None, False

    def show_qr_now(self, phase_start):
        """Whether to show the code in the QR phase that began then; decided once per phase."""
        phase = round(phase_start)
        if phase != self.qr_phase:
            self.qr_phase, self.qr_visible = phase, LINK_CHECK.reachable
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
        return [(offset + copy * self.strip // len(TEXT_COLORS) + shift, color)
                for copy, (color, shift) in enumerate(zip(TEXT_COLORS, TEXT_SHIFT))]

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
            for i, column in enumerate(self.black_columns if color == (0, 0, 0) else self.text_columns):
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


def plan():
    """Return (start time of each background, start times of the QR phases, length of the whole cycle).

    A background that follows a QR phase starts together with it, on the displays that don't show the code.
    """
    starts, qr_starts, pos = [], [], 0.0
    for i in range(len(BACKGROUNDS) + 1):  # one extra round for the way back to the first background
        starts.append(pos)
        if i in QR_AFTER and QR_CODE and QR_SECONDS > 0:
            qr_starts.append(pos)
            pos += QR_SECONDS
        if i < len(BACKGROUNDS):
            pos += BACKGROUND_INTERVAL
    starts[0] = starts.pop()
    return starts, qr_starts, pos


def seconds_into(background, t):
    """Seconds since this background started; keeps counting while it fades into the next one."""
    starts, _, cycle = plan()
    return (t - starts[BACKGROUNDS.index(background)]) % cycle


def qr_seconds_into(t):
    """Seconds since the current QR phase started, or None outside of one."""
    _, qr_starts, cycle = plan()
    return next((t % cycle - start for start in qr_starts if 0 <= t % cycle - start < QR_SECONDS), None)


def mix(a, b, k):
    """Color between a (k=0) and b (k=1)."""
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def scatter(x, y, n):
    """Repeatable pseudo-random number in [0, 1) for a position and step."""
    h = (x * 374761393 + y * 668265263 + n * 1274126177 + 97) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65536


def text_light(level):
    """(brightness, boost) for a column: dimmed near white text, boost up to 1 behind black text."""
    return min(1.0, level / 0.75), max(0.0, min(1.0, (level - 0.6) / 0.3))


def windows_evening(w, h, t):
    """People switching their lights on and off."""
    grid = []
    for y in range(h):
        row = []
        for x in range(w):
            step = t * (0.35 + 0.5 * scatter(x, y, 1)) + 7 * scatter(x, y, 2)
            n = int(step)
            before, after = scatter(x, y, n % 997 + 10) < 0.6, scatter(x, y, (n + 1) % 997 + 10) < 0.6
            row.append(before + (after - before) * min(1.0, (step - n) * 6))
        grid.append(row)
    return grid


def windows_wave(w, h, t):
    waves = max(1, round(w / 11))  # whole waves, so they join up around the ring
    return [[(0.5 + 0.5 * math.sin(2 * math.pi * (waves * x / w - t * 0.45) + y * 0.7)) ** 1.5
             for x in range(w)] for y in range(h)]


def windows_heart(w, h, t):
    shape = HEART if h >= len(HEART) else HEART_SMALL
    beat = t * 1.1 % 1
    level = 0.55 + 0.45 * max(math.exp(-((beat - 0.1) / 0.07) ** 2), 0.8 * math.exp(-((beat - 0.35) / 0.07) ** 2))
    grid = [[0.04] * w for _ in range(h)]
    pitch = min(w, 11)
    for left in range((pitch - len(shape[0])) // 2, w - len(shape[0]) + 1, pitch):
        for y, line in enumerate(shape):
            for x, c in enumerate(line):
                if c == "#":
                    grid[(h - len(shape)) // 2 + y][left + x] = level
    return grid


def windows_pong(w, h, t):
    def bounce(pos, size):
        return abs(pos % (2 * size) - size)
    grid = [[0.04] * w for _ in range(h)]
    ball_x, ball_y = 1 + round(bounce(t * w * 0.55, w - 3)), round(bounce(t * h * 0.62 + 1, h - 1))
    paddle = 3 if h >= 6 else 2
    top = max(0, min(h - paddle, ball_y - paddle // 2))
    for y in range(top, top + paddle):
        grid[y][0] = grid[y][w - 1] = 0.9
    grid[ball_y][ball_x] = 1.0
    return grid


WINDOW_PATTERNS = [windows_evening, windows_wave, windows_heart, windows_pong]


def blinkenlights_background(d, t, levels):
    """A building at night whose windows are big pixels, after the CCC's Blinkenlights (2001)."""
    cell_w, cell_h = (5, 3) if d.ring else (4, 4)  # one window with the wall right of and below it
    w, h = d.cols // cell_w, d.rows // cell_h
    pos = seconds_into(blinkenlights_background, t) / WINDOW_PATTERN_SECONDS
    n = int(pos)
    pattern, upcoming = (WINDOW_PATTERNS[i % len(WINDOW_PATTERNS)] for i in (n, n + 1))
    grid, bluish = pattern(w, h, t), float(pattern is windows_evening)
    k = 1 - (n + 1 - pos) * WINDOW_PATTERN_SECONDS  # the last second blends into the next pattern
    if k > 0:
        grid = [[a + (b - a) * k for a, b in zip(ra, rb)] for ra, rb in zip(grid, upcoming(w, h, t))]
        bluish += ((upcoming is windows_evening) - bluish) * k
    cold = mix(WINDOW_LIT, WINDOW_BLUISH, bluish)
    lit = [[cold if scatter(x, y, 5) < 0.1 else WINDOW_LIT for x in range(w)] for y in range(h)]
    # Behind black text, dark windows and walls glow a little, so the letters stay readable.
    light = [text_light(level) for level in levels]
    wall = [tuple(int(c * s) for c in mix(WINDOW_WALL, WINDOW_LIT, 0.1 * boost)) for s, boost in light]
    frame = []
    for y in range(d.rows):
        wy, in_y = divmod(y, cell_h)
        if in_y == cell_h - 1:
            frame.append(list(wall))
            continue
        row = []
        for x, (s, boost) in enumerate(light):
            wx, in_x = divmod(x, cell_w)
            if in_x == cell_w - 1:
                row.append(wall[x])
            else:
                r, g, b = mix(WINDOW_DARK, lit[wy][wx], max(grid[wy][wx], 0.26 * boost))
                row.append((int(r * s), int(g * s), int(b * s)))
        frame.append(row)
    return frame


def fairydust_background(d, t, levels):
    """The CCC's rocket Fairydust lifting off, trailing glitter; on the ring it flies laps instead."""
    into = seconds_into(fairydust_background, t)
    rows, cols = d.rows, d.cols
    flying = max(0.0, into - LIFTOFF)
    thrust = max(0.0, min(1.0, (into - IGNITION) / 1.5))
    # Gentler than elsewhere: against the dark sky, strong differences stand out too much.
    light = [(0.5 + 0.5 * s, boost) for s, boost in map(text_light, levels)]
    frame = [[mix(mix(SKY_TOP, SKY_BOTTOM, y / (rows - 1)), SKY_BEHIND_BLACK, boost) for _, boost in light]
             for y in range(rows)]

    def paint(x, y, color, k):
        x, y = int(x // 1), int(y // 1)
        if d.ring:
            x %= cols
        if 0 <= x < cols and 0 <= y < rows and k > 0:
            frame[y][x] = mix(frame[y][x], color, min(1.0, k))

    # Distance flown: speeds up for 4 seconds, then stays constant.
    travel = flying * flying / 8 if flying < 4 else flying - 2
    for i in range(rows * cols // 28):
        depth = 0.4 + 0.6 * scatter(i, 3, 0)
        x, y = scatter(i, 1, 0) * cols, scatter(i, 2, 0) * rows
        twinkle = depth * (0.65 + 0.35 * math.sin(t * (1 + 2 * scatter(i, 4, 0)) + i))
        if d.ring:
            paint(x, y, STAR, twinkle)
        else:  # the camera follows the rocket, so the stars rush down
            y = (y + travel * 16 * depth) % rows
            for tail in range(1 + int(2.5 * depth * min(1.0, flying / 4))):
                paint(x, y - tail, STAR, twinkle / (1 + tail))

    flicker = int(t * 15) % 9973
    shake = flicker % 2 if thrust > 0 and flying < 1 else 0
    if d.ring:
        sprite = ROCKET_SIDE
        left, top = 20 + shake + int(travel * 34), (rows - len(sprite)) // 2
        nozzle, middle = left - 1, top + len(sprite) // 2
        length = 1 + thrust * (5 + 4 * scatter(flicker, 1, 7))
    else:
        sprite = ROCKET
        climb = min(1.0, flying / 4)
        leaving = max(0.0, into - ROCKET_LEAVES)
        left = (cols - len(sprite[0])) // 2 + shake
        top = math.floor(rows - 2 - len(sprite) - 4 * climb * climb * (3 - 2 * climb) - 3 * leaving * leaving)
        nozzle, middle = top + len(sprite), left + len(sprite[0]) // 2
        length = 1 + thrust * (3 + 4 * scatter(flicker, 1, 7))
        ground = rows - 2 + int(travel * 16)
        for y in range(ground, rows):
            for x in range(cols):
                paint(x, y, GROUND, 1)
        # Steam around the launch pad, turning into a big cloud at ignition.
        spread = 7 + 17 * thrust
        for y in range(max(0, ground - 5), min(rows, ground + 1)):
            for x in range(cols):
                near = 1 - abs(x - middle) / spread - (ground - y) / (2 + 4 * thrust)
                puff = 0.5 + 0.5 * math.sin(x * 0.9 + t * 3 + math.sin(y * 1.7 - t * 2) * 2)
                paint(x, y, SMOKE, near * (0.35 + 0.65 * puff))

    # along: distance behind the nozzle, across: distance from the middle of the trail
    def behind(along, across, color, k):
        if d.ring:
            paint(nozzle - along, middle + across, color, k)
        else:
            paint(middle + across, nozzle + along, color, k)

    if flying > 0:
        reach = min(1.0, flying / 3) * (45 if d.ring else 14)
        for i in range(60 if d.ring else 45):
            life = t * (0.5 + 0.5 * scatter(i, 5, 0)) + scatter(i, 6, 0)
            age, born = life % 1, int(life) % 9973
            across = (scatter(i, 7, born) - 0.5) * (4 + (4 if d.ring else 26) * age)
            sparkle = 0.4 + 0.6 * scatter(i, 8, flicker)
            behind(age * reach, across + 0.5, GLITTER[i % len(GLITTER)], (1 - age) * sparkle * 1.3)
    if thrust > 0:
        for along in range(int(length) + 1):
            k = along / length
            color = mix(FLAME[0], FLAME[1], k * 2) if k < 0.5 else mix(FLAME[1], FLAME[2], min(1.0, k * 2 - 1))
            half = 1 if k < 0.65 else 0
            for across in range(-half, half + 1):
                behind(along, across, color, 1.15 - 0.6 * k)
    for y, line in enumerate(sprite):
        for x, c in enumerate(line):
            if c != ".":
                paint(left + x, top + y, ROCKET_COLORS[c], 1)
    return [[(int(r * s), int(g * s), int(b * s)) for (r, g, b), (s, _) in zip(row, light)] for row in frame]


def unicorn_background(d, t, levels):
    """A queasy unicorn puking a rainbow; on the ring the rainbow runs all the way around."""
    rows, cols = d.rows, d.cols
    phase = seconds_into(unicorn_background, t) % UNICORN_PERIOD
    since = phase - UNICORN_QUEASY
    puking = 0 <= since < UNICORN_PUKE
    if since < 0:
        sick = phase / UNICORN_QUEASY
    else:
        sick = max(0.0, 1 - since)
    light = [text_light(level) for level in levels]

    # Sky with a few drifting clouds; whole waves, so they join up around the ring.
    waves = 2 * math.pi / cols * (5 if d.ring else 2)
    frame = []
    for y in range(rows):
        sky = mix(DAY_TOP, DAY_BOTTOM, y / (rows - 1))
        height = math.sin(y * 0.55 + 1)
        frame.append([mix(sky, CLOUD, max(0.0, math.sin(x * waves + t * 0.4 + y * 0.12) * height - 0.35)) for x in range(cols)])

    sprite = UNICORN_SMALL if d.ring else UNICORN
    left = 1 + (int(t * 12) % 2 if sick > 0.5 else 0)  # shivers just before
    mouth_x, mouth_y = 1 + (10 if d.ring else 17), 7.0 if d.ring else 14.0
    # The rainbow leaves the mouth as a thin jet, widens, and flows on along the bottom (or around the ring).
    speed, reach = (62, cols - 11) if d.ring else (30, cols - mouth_x)
    front, back = since * speed, (since - UNICORN_PUKE) * speed
    fall, end_y, end_size = (12, 4.5, 6.0) if d.ring else (17, rows - 6.5, 11.0)
    for along in range(max(0, int(back)), min(reach, int(front) + 1)) if since > 0 else ():
        k = min(1.0, along / fall)
        wobble = math.sin(along * 0.35 - t * 9) * (0.6 if d.ring else 0.9) * k
        size = 2 + (end_size - 2) * k ** 0.7
        top = mouth_y + (end_y - mouth_y) * k * k + wobble - size / 2
        shine = 0.86 + 0.14 * math.sin(along * 0.7 - t * 14)
        x = (mouth_x + along) % cols
        for y in range(max(0, round(top)), min(rows, round(top + size))):
            band = RAINBOW[max(0, min(5, int((y + 0.5 - top) / size * 6)))]
            frame[y][x] = (band[0] * shine, band[1] * shine, band[2] * shine)
    # Droplets flying ahead of the front.
    if puking and front < reach:
        for i in range(8):
            x = int(mouth_x + front + 1 + 5 * scatter(i, 1, int(t * 10) % 997))
            y = int(end_y + (scatter(i, 2, int(t * 10) % 997) - 0.5) * (end_size + 3))
            if x < cols and 0 <= y < rows:
                frame[y][x] = RAINBOW[i % 6]

    for y, line in enumerate(sprite):
        for x, c in enumerate(line):
            if c == "." or y >= rows:
                continue
            if c == "T" and not puking:
                c = "S"  # mouth closed
            color = UNICORN_COLORS[c]
            if c in "WSP":
                color = mix(color, QUEASY, 0.75 * sick * min(1.0, x / len(line) * 1.6))
            frame[y][(left + x) % cols] = color
    return [[(int(r * s), int(g * s), int(b * s)) for (r, g, b), (s, _) in zip(row, light)] for row in frame]


def station_sign(d):
    """The whole sign as rows of colors; on the ring exactly one lap long."""
    small = d.rows < len(SIGN_ICON)
    icon, name = (SIGN_ICON_SMALL, SIGN_NAME_SMALL) if small else (SIGN_ICON, SIGN_NAME)
    pad, gap = (2, 5) if small else (3, 8)  # around the icon, around the name
    red = len(icon[0]) + 2 * pad
    width = d.cols if d.ring else red + 2 * gap + len(name[0])
    sign = [[SIGN_RED] * red + [SIGN_BLUE] * (width - red) for _ in range(d.rows)]
    below = 2 if small else 4  # rows of the "p" below the baseline; the name is centered without them
    for shape, left, extra in ((icon, pad, 0), (name, red + gap, below)):
        top = min(d.rows - len(shape), (d.rows - len(shape) + extra) // 2)
        for y, line in enumerate(shape):
            for x, c in enumerate(line):
                if c == "#":
                    sign[top + y][left + x] = SIGN_WHITE
    return sign


def transalpin_background(d, t, levels):
    """Swiss station sign for "Transalpin", without the scrolling text on top."""
    # Position from the frame number, like the text, so it moves in even steps.
    frame = max(0, round((seconds_into(transalpin_background, t) - SIGN_HOLD) * MAX_FPS))
    shift = math.floor(frame * abs(SCROLL_SPEED) * d.text_scale / MAX_FPS) % len(d.sign[0])
    return [[row[(x + shift) % len(row)] for x in range(d.cols)] for row in d.sign]


BACKGROUNDS = [rainbow_background, aurora_background, matrix_background, transalpin_background,
               blinkenlights_background, unicorn_background, fairydust_background]
WITHOUT_TEXT = {transalpin_background}  # shown without the scrolling text


def blend(old, new, k):
    """Smoothly mix two frames, k from 0 (old) to 1 (new)."""
    k = k * k * (3 - 2 * k)  # smoothstep
    return [[tuple(int(a + (b - a) * k) for a, b in zip(po, pn)) for po, pn in zip(ro, rn)]
            for ro, rn in zip(old, new)]


def scene(d, t):
    """Current background with its text; switches every BACKGROUND_INTERVAL with a crossfade."""
    levels = d.column_levels(t)

    def with_text(background):
        frame = background(d, t, levels)
        if background not in WITHOUT_TEXT:
            d.draw_text(frame, t)
        return frame

    current = min(BACKGROUNDS, key=lambda background: seconds_into(background, t))
    into = seconds_into(current, t)
    if into >= BACKGROUND_CROSSFADE or len(BACKGROUNDS) == 1:
        return with_text(current)
    previous = BACKGROUNDS[BACKGROUNDS.index(current) - 1]
    return blend(with_text(previous), with_text(current), into / BACKGROUND_CROSSFADE)


def render(d, t):
    into = qr_seconds_into(t)
    if into is None or not d.qr_screen or not d.show_qr_now(t - into):
        return scene(d, t)
    qr = min(1.0, into / QR_FADE, (QR_SECONDS - into) / QR_FADE) if QR_FADE > 0 else 1.0
    code = d.qr_screen.render(into)
    return blend(scene(d, t), code, qr) if qr < 1.0 else code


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
