"""A nuclear explosion: flash, shock wave, flying debris, mushroom cloud, falling ash —
followed by a 500 Internal Server Error crash screen triggered by the blast.
"""
import math

from luxeria.gfx import PERLIN, mix, scatter

BLAST_SECONDS = 2.8       # shorter, punchier mushroom cloud before the crash
BLAST_SPEED = 1.8         # playback speed multiplier for the explosion phase
ERROR_FADE = 0.25         # snappy transition from blast into the error screen
ERROR_SECONDS = 4.95      # how long the 500 Internal Server Error stays up
EXPLOSION_SECONDS = BLAST_SECONDS + ERROR_FADE + ERROR_SECONDS  # total animation length (8.0 s)
DEBRIS = 26               # pieces thrown out per explosion
GRAVITY = 20.0            # how fast they come down again
FLASH_LEVEL = 190         # 0-255; all pixels light up at once, so not full power
# One single flash that fades steadily: repeated flashing can be dangerous for some people.

FIRE = [(0, 0, 0), (110, 12, 0), (225, 60, 0), (255, 150, 15), (255, 225, 110), (255, 250, 220)]
SMOKE = (74, 52, 46)

# 500 Internal Server Error colors
ERR_BG = (28, 0, 0)
ERR_BORDER = (200, 16, 16)
ERR_DIVIDER = (150, 18, 18)
ERR_WHITE = (255, 255, 255)
ERR_TEXT = (255, 205, 195)
ERR_SHADOW = (85, 0, 0)

# Bold 7x7 digits for the giant "500" header
BIG_DIGITS = {
    "5": [
        "#######",
        "##.....",
        "######.",
        ".....##",
        ".....##",
        "##...##",
        ".#####.",
    ],
    "0": [
        ".#####.",
        "##...##",
        "##..###",
        "##.#.##",
        "###..##",
        "##...##",
        ".#####.",
    ],
}

# Crisp compact 3x5 font for "INTERNAL" / "SERVER ERROR" and the 9-row ring banner
SMALL_FONT = {
    "5": ["###", "#..", "###", "..#", "###"],
    "0": ["###", "#.#", "#.#", "#.#", "###"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "E": ["###", "#..", "##.", "#..", "###"],
    "I": ["#", "#", "#", "#", "#"],
    "L": ["#..", "#..", "#..", "#..", "###"],
    "N": ["###", "#.#", "#.#", "#.#", "#.#"],
    "O": ["###", "#.#", "#.#", "#.#", "###"],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "S": ["###", "#..", "###", "..#", "###"],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "V": ["#.#", "#.#", "#.#", "#.#", ".#."],
    " ": ["..", "..", "..", "..", ".."],
}


def fire(heat):
    """Color of glowing gas, heat 0 (dark) to 1 (white-hot)."""
    pos = max(0.0, min(0.999, heat)) * (len(FIRE) - 1)
    return mix(FIRE[int(pos)], FIRE[int(pos) + 1], pos % 1)


def _text_width(text, font, gap=1):
    if not text:
        return 0
    return sum(len(font[ch][0]) for ch in text) + gap * (len(text) - 1)


def _draw_text(frame, text, font, x0, y0, color, shadow=None, gap=1, wrap_cols=None):
    rows, cols = len(frame), len(frame[0])
    x = x0
    for ch in text:
        glyph = font[ch]
        w = len(glyph[0])
        for gy, line in enumerate(glyph):
            py = y0 + gy
            if not (0 <= py < rows):
                continue
            for gx, c in enumerate(line):
                if c == "#":
                    px = x + gx
                    if shadow is not None:
                        sx = (px + 1) % wrap_cols if wrap_cols else px + 1
                        sy = py + 1
                        if 0 <= sx < cols and 0 <= sy < rows:
                            frame[sy][sx] = shadow
                    if wrap_cols:
                        frame[py][px % wrap_cols] = color
                    elif 0 <= px < cols:
                        frame[py][px] = color
        x += w + gap


class ExplosionScreen:
    """One mushroom cloud in the middle; two on the round display, whose shock waves meet in between.

    After the blast settles, the display crashes into a 500 Internal Server Error screen.
    """

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring
        self.unit = 24 / rows  # everything below is measured in pixels of a display with 24 rows
        self.centers = [cols // 4, cols // 4 + cols // 2] if ring else [(cols - 1) / 2]
        self._err_base = self._build_error_base()

    def _build_error_base(self):
        """Pre-render the static 500 Internal Server Error layout for this display."""
        rows, cols = self.rows, self.cols
        frame = [[ERR_BG] * cols for _ in range(rows)]
        for x in range(cols):
            frame[0][x] = ERR_BORDER
            frame[rows - 1][x] = ERR_BORDER

        if self.ring or rows < 24 or cols < 48:
            # Round display: static border only; banner text scrolls smoothly in render_error()
            return frame

        # Square 24x48 display: big bold "500" + divider + "INTERNAL" + "SERVER ERROR"
        w500 = _text_width("500", BIG_DIGITS, gap=2)
        _draw_text(frame, "500", BIG_DIGITS, (cols - w500) // 2, 2, ERR_WHITE, shadow=ERR_SHADOW, gap=2)
        for x in range(2, cols - 2):
            frame[10][x] = ERR_DIVIDER

        w_int = _text_width("INTERNAL", SMALL_FONT, gap=1)
        _draw_text(frame, "INTERNAL", SMALL_FONT, (cols - w_int) // 2, 12, ERR_TEXT, gap=1)

        w_srv = _text_width("SERVER ERROR", SMALL_FONT, gap=1)
        _draw_text(frame, "SERVER ERROR", SMALL_FONT, (cols - w_srv) // 2, 18, ERR_WHITE, gap=1)
        return frame

    def render_error(self, err_into):
        """Render the 500 Internal Server Error screen `err_into` seconds after the crash."""
        frame = [list(row) for row in self._err_base]
        rows, cols = self.rows, self.cols

        if self.ring or rows < 24 or cols < 48:
            top = max(1, (rows - 5) // 2)
            # Single full-ring banner ("500 INTERNAL SERVER ERROR" = 94 px on 110-col ring) scrolling smoothly left
            x0 = -int(err_into * 12)
            _draw_text(frame, "500", SMALL_FONT, x0, top, ERR_WHITE, gap=1, wrap_cols=cols)
            _draw_text(frame, "INTERNAL SERVER ERROR", SMALL_FONT, x0 + _text_width("500 ", SMALL_FONT, gap=1) + 1, top, ERR_TEXT, gap=1, wrap_cols=cols)
            return frame

        # Gentle progressive line reveal over the first 0.5 s (no strobing)
        if err_into < 0.25:
            for y in range(10, rows - 1):
                frame[y] = [ERR_BG] * cols
        elif err_into < 0.45:
            for y in range(18, rows - 1):
                frame[y] = [ERR_BG] * cols
        return frame

    def across(self, x):
        """Horizontal distance to the nearest explosion, negative on its left."""
        offsets = [x - center for center in self.centers]
        if self.ring:
            offsets = [(o + self.cols / 2) % self.cols - self.cols / 2 for o in offsets]
        return min(offsets, key=abs) * self.unit

    def _render_blast(self, into):
        grow = 1 - math.exp(-max(0.0, into - 0.3) / 1.2)
        hot = math.exp(-into / 2.6)
        flash = max(0.0, 1 - into / 1.6) ** 2
        glow = math.exp(-into / 1.8)
        wave = (into - 0.4) * 26           # radius of the shock wave
        cap_height, cap_w, cap_h = 3 + 13 * grow, 3 + 11.5 * grow, 2.5 + 3.8 * grow
        tick = math.floor(into * 12)       # the ground shakes at first
        shake = 1.6 * max(0.0, 1 - into / 2.5) * self.unit
        shake_x, shake_y = (shake * (scatter(tick, i, 5) - 0.5) for i in (1, 2))
        columns = [self.across(x) for x in range(self.cols)]
        frame = []
        for y in range(self.rows):
            h = (self.rows - 1 - y) * self.unit + shake_y  # height above the ground
            row = []
            for x, dx in enumerate(columns):
                dx += shake_x
                # the sky glows around the fireball
                far = math.hypot(dx, h - cap_height)
                light = glow * max(0.0, 1 - far / 42)
                color = (150 * light, 46 * light, 14 * light)
                # cloud: cap, stem and the dust along the ground; `body` is above 0 inside
                cap = 1 - math.hypot(dx / cap_w, (h - cap_height) / (cap_h * (1 if h > cap_height else 0.75)))
                stem_w = 1.8 + 1.7 * grow + 5 * math.exp(-h / 2.2) * grow
                stem = 1 - abs(dx) / stem_w if h < cap_height else -1.0
                dust = 1 - math.hypot(dx / (4 + 19 * grow), h / (1.5 + 2.2 * grow))
                body = max(cap, 0.8 * stem, 0.7 * dust)
                if into > 0.2 and body > -0.35:
                    # x wraps with the nearest explosion, so the billows have no seam on the round display
                    billow = PERLIN.noise(dx * 0.23 + 40, h * 0.23 - into * 0.9, into * 0.35 + 7)
                    body += 0.45 * billow
                    if body > 0:
                        heat = hot * (0.5 + 0.75 * body) + 0.45 * billow * (0.35 + hot)
                        shade = 0.75 + 0.9 * billow
                        smoke = tuple(c * shade for c in SMOKE)
                        burning = fire(heat)
                        cloud = tuple(max(a, b) for a, b in zip(smoke, burning))
                        color = mix(color, cloud, min(1.0, body * 5))
                # shock wave, a thin bright shell
                if wave > 0:
                    edge = 1 - abs(math.hypot(dx, h) - wave) / 2.5
                    if edge > 0:
                        color = mix(color, (255, 235, 200), edge * max(0.0, 1 - wave / 75) * 0.85)
                # glowing ash drifts down at the end
                if into > 2.5:
                    fall = math.floor(y - into * 5 * (0.7 + 0.6 * scatter(x, 3, 1)))
                    if scatter(x, fall, 9) < 0.035:
                        color = mix(color, (255, 120, 30), min(1.0, (into - 2.5) / 1.5) * 0.7)
                if flash > 0:
                    color = mix(color, (FLASH_LEVEL, FLASH_LEVEL * 0.93, FLASH_LEVEL * 0.8), flash)
                row.append(tuple(max(0, min(255, int(c))) for c in color))
            frame.append(row)
        self.draw_debris(frame, into - 0.3)
        return frame

    def render(self, t, into):
        """Frame at `into` seconds after the start."""
        if into < BLAST_SECONDS:
            return self._render_blast(into * BLAST_SPEED)
        err_into = into - BLAST_SECONDS
        err_frame = self.render_error(err_into)
        if err_into >= ERROR_FADE:
            return err_frame
        blast_frame = self._render_blast(into * BLAST_SPEED)
        k = err_into / ERROR_FADE
        k = k * k * (3 - 2 * k)
        return [
            [tuple(int(a + (b - a) * k) for a, b in zip(p1, p2)) for p1, p2 in zip(r1, r2)]
            for r1, r2 in zip(blast_frame, err_frame)
        ]

    def draw_debris(self, frame, flying):
        """Glowing pieces that fly off in arcs and cool down, `flying` seconds after they were thrown."""
        for number, center in enumerate(self.centers):
            for i in range(DEBRIS):
                speed_x, speed_y = (scatter(i, number, n) for n in (21, 22))
                speed_x = (6 + 24 * speed_x) * (1 if i % 2 else -1)
                speed_y = 10 + 19 * speed_y
                for age, strength in ((flying - 0.07, 0.4), (flying, 1.0)):  # a short tail, then the piece
                    height = 2 + speed_y * age - GRAVITY * age * age / 2
                    if age < 0 or height < 0:
                        continue
                    x = round(center + speed_x * age / self.unit)
                    y = self.rows - 1 - round(height / self.unit)
                    if self.ring:
                        x %= self.cols
                    if 0 <= x < self.cols and 0 <= y < self.rows:
                        glowing = fire(max(0.3, 0.95 - 0.25 * age))
                        frame[y][x] = tuple(int(c) for c in mix(frame[y][x], glowing, strength))
