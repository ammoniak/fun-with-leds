"""Stream "Luxeria" animations to the LED displays over UDP.

Each display gets one packet per frame: rows x cols x 3 bytes (R, G, B),
sent row by row, pixel by pixel. All displays are driven from one loop with the
same clock, so their backgrounds (rainbow, aurora, matrix rain) switch together
every BACKGROUND_INTERVAL seconds. The schedule follows the wall clock, so it
stays in step across restarts.
"""
import colorsys
import math
import random
import socket
import time

# ring=True: the pixels wrap around (round display), so noise and text wrap seamlessly.
# text_scale: each font pixel becomes text_scale x text_scale display pixels.
DISPLAYS = [
    dict(name="round", host="151.218.14.87", port=54321, rows=9, cols=110, ring=True, text_scale=1),
    dict(name="square", host="151.218.14.75", port=54321, rows=24, cols=48, ring=False, text_scale=2),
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
TEXT_BACKGROUND = {(255, 255, 255): 0.3}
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

# 5x7 glyphs, one string per row, '#' = lit.
FONT = {
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"],
    "x": [".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "e": [".....", ".....", ".###.", "#...#", "#####", "#....", ".###."],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "i": ["..#..", ".....", ".##..", "..#..", "..#..", "..#..", ".###."],
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".####"],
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

    def __init__(self, name, host, port, rows, cols, ring, text_scale):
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
        self.text_top = (rows - 7 * text_scale) // 2
        width = len(self.text_columns)
        self.strip = cols if ring else len(TEXT_COLORS) * (width + TEXT_GAP * text_scale)
        self.matrix_drops = self._make_matrix_drops()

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


def background(d, t):
    """Current background; switches every BACKGROUND_INTERVAL with a crossfade."""
    levels = d.column_levels(t)
    slot = int(t // BACKGROUND_INTERVAL)
    current = BACKGROUNDS[slot % len(BACKGROUNDS)]
    into = t - slot * BACKGROUND_INTERVAL
    if into >= BACKGROUND_CROSSFADE or len(BACKGROUNDS) == 1:
        return current(d, t, levels)
    previous = BACKGROUNDS[(slot - 1) % len(BACKGROUNDS)]
    k = into / BACKGROUND_CROSSFADE
    k = k * k * (3 - 2 * k)  # smoothstep
    old, new = previous(d, t, levels), current(d, t, levels)
    return [[tuple(int(a + (b - a) * k) for a, b in zip(po, pn)) for po, pn in zip(ro, rn)]
            for ro, rn in zip(old, new)]


def render(d, t):
    frame = background(d, t)
    d.draw_text(frame, t)
    return frame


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
