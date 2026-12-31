"""Umparken: Swiss license plate CH 123456, car blocking the way, someone trying to push it,
and the punchline "SCHIEBEN HEISST NICHT UMPARKEN!".

Shown on both displays (24x48 flat and 9x110 ring) while an "Umparken" clip plays.
"""
import math

from luxeria.gfx import mix
from luxeria.timetable import LETTERS, write

UMPARKEN_SECONDS = 14.5

# Palette (high contrast, LED-safe, no rapid strobing)
BG_DARK = (6, 8, 18)
BG_ROAD = (22, 24, 30)
BG_CURB = (45, 45, 52)
HEADER_BLUE = (12, 34, 125)
WHITE = (242, 242, 245)
PLATE_BG = (232, 234, 238)
PLATE_EDGE = (85, 92, 108)
PLATE_INK = (16, 20, 30)
YELLOW = (255, 208, 32)
AMBER = (255, 145, 15)
RED = (235, 28, 28)
DARK_RED = (145, 12, 18)
CAR_BODY = (38, 155, 235)
CAR_ROOF = (24, 115, 195)
CAR_WINDOW = (165, 225, 255)
CAR_WHEEL = (32, 34, 40)
CAR_HUB = (155, 160, 170)
HEADLIGHT = (255, 240, 170)
TAILLIGHT = (235, 25, 25)
SKIN = (255, 205, 155)
SHIRT = (75, 215, 110)
PANTS = (45, 95, 205)
SWEAT = (95, 225, 255)
TRAM_RED = (220, 22, 28)
TRAM_WHITE = (228, 228, 232)
NO_PARK_BLUE = (18, 65, 185)


def blend(a, b, k):
    """Integer RGB blend using luxeria.gfx.mix."""
    return tuple(max(0, min(255, int(round(v)))) for v in mix(a, b, k))


def text_width(text):
    """Pixel width of `text` in the 3x5 LETTERS font."""
    if not text:
        return 0
    return sum(len(LETTERS[c][0]) + 1 for c in text) - 1


def draw_rect(put, x0, y0, w, h, color):
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            put(x, y, color)


def draw_hazard_row(put, cols, y, shift):
    """Calm diagonal yellow/black/red warning stripe along a single row."""
    for x in range(cols):
        band = ((x + shift) // 3) % 2
        put(x, y, YELLOW if band == 0 else RED)


def draw_no_parking(put, cx, cy, radius=3):
    """Classic round Halteverbot sign (blue circle, red rim and slash)."""
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            dist = math.hypot(dx, dy)
            if dist <= radius + 0.35:
                if dist >= radius - 0.75 or abs(dx - dy) <= 0.75:
                    put(cx + dx, cy + dy, RED)
                else:
                    put(cx + dx, cy + dy, NO_PARK_BLUE)


def draw_swiss_shield(put, x0, y0):
    """5x5 Swiss cross emblem."""
    draw_rect(put, x0, y0, 5, 5, RED)
    for d in (-1, 0, 1):
        put(x0 + 2 + d, y0 + 2, WHITE)
        put(x0 + 2, y0 + 2 + d, WHITE)


def draw_big_car(put, x0, y0, blink=False, wheel_phase=0):
    """19x9 pixel-art car facing right, with optional hazard blinkers."""
    # Roof & windows (rows 0..3)
    draw_rect(put, x0 + 4, y0, 10, 1, CAR_ROOF)
    draw_rect(put, x0 + 3, y0 + 1, 12, 3, CAR_BODY)
    draw_rect(put, x0 + 4, y0 + 1, 4, 2, CAR_WINDOW)
    draw_rect(put, x0 + 10, y0 + 1, 4, 2, CAR_WINDOW)
    # Main body (rows 4..6)
    draw_rect(put, x0 + 1, y0 + 4, 17, 3, CAR_BODY)
    draw_rect(put, x0, y0 + 5, 19, 2, CAR_ROOF)
    # Bumpers & lights
    put(x0, y0 + 4, AMBER if blink else TAILLIGHT)
    put(x0, y0 + 5, TAILLIGHT)
    put(x0 + 18, y0 + 4, AMBER if blink else HEADLIGHT)
    put(x0 + 18, y0 + 5, HEADLIGHT)
    # Blinker glow halo when active
    if blink:
        put(x0 - 1, y0 + 4, blend(AMBER, BG_DARK, 0.55))
        put(x0 + 19, y0 + 4, blend(AMBER, BG_DARK, 0.55))
    # Wheels (rows 6..8)
    for wx in (x0 + 3, x0 + 13):
        draw_rect(put, wx, y0 + 6, 3, 3, CAR_WHEEL)
        hub_x = wx + 1 + (wheel_phase % 2) * 0
        put(hub_x, y0 + 7, CAR_HUB)


def draw_small_car(put, x0, y0, blink=False):
    """13x6 pixel-art car for the 9-row ring display."""
    draw_rect(put, x0 + 3, y0, 7, 1, CAR_ROOF)
    draw_rect(put, x0 + 2, y0 + 1, 9, 2, CAR_BODY)
    draw_rect(put, x0 + 3, y0 + 1, 3, 1, CAR_WINDOW)
    draw_rect(put, x0 + 7, y0 + 1, 3, 1, CAR_WINDOW)
    draw_rect(put, x0, y0 + 3, 13, 2, CAR_BODY)
    put(x0, y0 + 3, AMBER if blink else TAILLIGHT)
    put(x0 + 12, y0 + 3, AMBER if blink else HEADLIGHT)
    for wx in (x0 + 2, x0 + 9):
        put(wx, y0 + 4, CAR_WHEEL)
        put(wx + 1, y0 + 4, CAR_WHEEL)
        put(wx, y0 + 5, CAR_WHEEL)
        put(wx + 1, y0 + 5, CAR_HUB)


def draw_pusher_big(put, x0, y0, step, pushing=True):
    """7x9 person leaning forward and pushing to the right."""
    lean = 1 if pushing else 0
    # Head
    draw_rect(put, x0 + 2 + lean, y0, 2, 2, SKIN)
    # Torso leaning forward
    draw_rect(put, x0 + 1 + lean, y0 + 2, 2, 3, SHIRT)
    # Outstretched arms pushing bumper
    if pushing:
        put(x0 + 4, y0 + 2, SHIRT)
        put(x0 + 5, y0 + 2, SKIN)
        put(x0 + 6, y0 + 2, SKIN)
        put(x0 + 4, y0 + 3, SHIRT)
        put(x0 + 5, y0 + 3, SKIN)
    else:
        put(x0 + 3, y0 + 3, SKIN)
    # Legs striding / bracing
    if step % 2 == 0:
        put(x0 + 1, y0 + 5, PANTS)
        put(x0, y0 + 6, PANTS)
        put(x0, y0 + 7, PANTS)
        put(x0 + 3, y0 + 5, PANTS)
        put(x0 + 3, y0 + 6, PANTS)
        put(x0 + 4, y0 + 7, PANTS)
    else:
        put(x0 + 1, y0 + 5, PANTS)
        put(x0 + 1, y0 + 6, PANTS)
        put(x0 + 1, y0 + 7, PANTS)
        put(x0 + 3, y0 + 5, PANTS)
        put(x0 + 4, y0 + 6, PANTS)
        put(x0 + 4, y0 + 7, PANTS)


def draw_pusher_small(put, x0, y0, step):
    """5x6 person pushing right on the 9-row ring display."""
    put(x0 + 2, y0, SKIN)
    put(x0 + 1, y0 + 1, SHIRT)
    put(x0 + 2, y0 + 1, SHIRT)
    put(x0 + 3, y0 + 1, SKIN)
    put(x0 + 4, y0 + 1, SKIN)
    put(x0 + 1, y0 + 2, SHIRT)
    put(x0 + 2, y0 + 2, SHIRT)
    put(x0 + 1, y0 + 3, PANTS)
    put(x0 + 2, y0 + 3, PANTS)
    if step % 2 == 0:
        put(x0, y0 + 4, PANTS)
        put(x0 + 3, y0 + 4, PANTS)
    else:
        put(x0 + 1, y0 + 4, PANTS)
        put(x0 + 2, y0 + 4, PANTS)


def draw_red_x(put, cx, cy, half_size, thickness=1, color=RED):
    """Bold forbidden X stamp."""
    for dy in range(-half_size, half_size + 1):
        for dx in range(-half_size, half_size + 1):
            if abs(dx - dy) <= thickness or abs(dx + dy) <= thickness:
                put(cx + dx, cy + dy, color)


class UmparkenScreen:
    """Three-act Umparken announcement visual for 24x48 flat and 9x110 ring displays."""

    def __init__(self, rows, cols, ring):
        self.rows = rows
        self.cols = cols
        self.ring = ring

    def canvas(self, color=BG_DARK):
        frame = [[color] * self.cols for _ in range(self.rows)]

        def put(x, y, pixel):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = pixel

        return frame, put

    def render(self, t, into):
        t = max(0.0, into)
        if self.ring:
            return self.render_ring(t)
        return self.render_square(t)

    # ------------------------------------------------------------------
    # 24 x 48 LARGE DISPLAY
    # ------------------------------------------------------------------
    def render_square(self, t):
        if t < 4.8:
            return self._sq_plate(t)
        if t < 6.8:
            return self._sq_blocked(t - 4.8)
        if t < 9.5:
            return self._sq_pushing(t - 6.8)
        return self._sq_finale(t - 9.5)

    def _sq_plate(self, phase):
        """Act 1 (0.0 - 4.8s): Halteverbot + UMPARKEN! + Swiss plate CH 123456."""
        frame, put = self.canvas(BG_DARK)
        # Top announcement bar
        draw_rect(put, 0, 0, self.cols, 9, HEADER_BLUE)
        draw_no_parking(put, 5, 4, radius=3)
        pulse = 0.5 + 0.5 * math.sin(phase * 4.5)
        title_color = blend(YELLOW, WHITE, 0.25 * pulse)
        write(put, 11, 2, "UMPARKEN!", title_color)

        # Subtle calm hazard strip between header and plate
        draw_hazard_row(put, self.cols, 9, int(phase * 6))

        # Swiss license plate slides gently up into place during first 0.6s
        slide = int(round(max(0.0, 1.0 - phase / 0.6) ** 2 * 10))
        py = 11 + slide
        # Plate frame (46 x 11)
        draw_rect(put, 1, py, 46, 11, PLATE_EDGE)
        draw_rect(put, 2, py + 1, 44, 9, PLATE_BG)
        # Swiss cross shield on left
        draw_swiss_shield(put, 3, py + 3)
        # Reveal plate digits cleanly left-to-right synced with spoken "CH 123456"
        plate_text = "CH 123456"
        shown_chars = len(plate_text) if phase >= 2.2 else max(2, int((phase / 2.2) * len(plate_text)) + 1)
        write(put, 10, py + 3, plate_text[:shown_chars], PLATE_INK)
        # Gentle highlight sweep across plate after full reveal
        if phase >= 2.4:
            sweep = int((phase - 2.4) * 28) % 58
            for dy in range(1, 10):
                sx = sweep - dy
                if 2 <= sx <= 45 and 0 <= py + dy < self.rows:
                    cur = frame[py + dy][sx]
                    if cur == PLATE_BG:
                        frame[py + dy][sx] = WHITE
        return frame

    def _sq_blocked(self, phase):
        """Act 2a (4.8 - 6.8s): Car parked in the way with hazard lights + honking train."""
        frame, put = self.canvas(BG_DARK)
        # Road & no-parking curb
        draw_rect(put, 0, 19, self.cols, 5, BG_ROAD)
        for x in range(self.cols):
            put(x, 22, YELLOW if (x // 4) % 2 == 0 else BG_CURB)

        # Header "IM WEG!"
        draw_no_parking(put, 5, 4, radius=3)
        write(put, 13, 2, "IM WEG!", YELLOW if int(phase * 2) % 2 == 0 else RED)

        # Impatient red train/tram nose on the left honking
        draw_rect(put, 0, 10, 9, 9, TRAM_RED)
        draw_rect(put, 0, 12, 6, 3, CAR_WINDOW)
        draw_rect(put, 0, 16, 9, 1, TRAM_WHITE)
        put(8, 17, HEADLIGHT)
        put(2, 19, CAR_WHEEL)
        put(6, 19, CAR_WHEEL)
        # Honk waves between tram and car
        if int(phase * 3) % 2 == 0:
            put(11, 12, YELLOW)
            put(12, 13, YELLOW)
            put(11, 14, YELLOW)
            put(14, 11, AMBER)
            put(15, 13, AMBER)
            put(14, 15, AMBER)

        # Car parked illegally in the middle with gentle 1.5 Hz hazard lights
        blink = math.sin(phase * 2 * math.pi * 1.5) > 0
        draw_big_car(put, 21, 11, blink=blink)
        return frame

    def _sq_pushing(self, phase):
        """Act 2b (6.8 - 9.5s): Person tries to push the car -> big red X stamp!"""
        frame, put = self.canvas(BG_DARK)
        # Road
        draw_rect(put, 0, 19, self.cols, 5, BG_ROAD)
        for x in range(self.cols):
            put(x, 22, YELLOW if (x // 4) % 2 == 0 else BG_CURB)

        # Header
        if phase < 2.0:
            write(put, 6, 2, "SCHIEBEN?", WHITE)
        else:
            write(put, 14, 2, "NEIN!", RED)

        # Person walks up (0..0.45s), then strains pushing car forward by 3 px (0.45..2.0s)
        if phase < 0.45:
            walk = phase / 0.45
            px = int(round(4 + walk * 9))
            cx = 20
            pushing = False
            step = int(phase * 8)
        else:
            effort = min(1.0, (phase - 0.45) / 1.55)
            # Slow jerky inching forward + slight strain wobble
            nudge = int(effort * 3.6)
            wobble = 1 if (effort < 0.95 and int(phase * 6) % 2 == 0) else 0
            cx = 20 + nudge
            px = 13 + nudge + (0 if wobble else 0)
            pushing = True
            step = int(phase * 5)

        blink = math.sin(phase * 2 * math.pi * 1.5) > 0
        draw_big_car(put, cx, 11, blink=blink, wheel_phase=step)
        draw_pusher_big(put, px, 12, step, pushing=pushing)

        # Animated sweat drops popping off forehead while pushing
        if pushing and phase < 2.05:
            drop_t = (phase - 0.45) * 4.0
            dy = int(drop_t) % 3
            put(px + 1, 10 - dy, SWEAT)
            if int(drop_t) % 2 == 0:
                put(px - 1, 11 - (dy // 2), SWEAT)

        # Stamp a bold red X over the pushing attempt during 2.0..2.7s
        if phase >= 2.0:
            grow = min(1.0, (phase - 2.0) / 0.25)
            half = max(2, int(round(7 * grow)))
            draw_red_x(put, 24, 15, half, thickness=1, color=RED)

        return frame

    def _sq_finale(self, phase):
        """Act 3 (9.5 - 14.5s): Bold punchline 'SCHIEBEN HEISST NICHT UMPARKEN!'"""
        frame, put = self.canvas(BG_DARK)
        # Calm scrolling hazard borders top & bottom
        shift = int(phase * 6)
        draw_hazard_row(put, self.cols, 0, shift)
        draw_hazard_row(put, self.cols, self.rows - 1, -shift)

        # Line 1: SCHIEBEN (31 px, centered at x=8)
        write(put, 8, 2, "SCHIEBEN", WHITE)

        # Line 2: HEISST (x=1..23) + [NICHT] in white on a bold red badge (x=26..46)
        if phase >= 0.35:
            write(put, 1, 10, "HEISST", YELLOW)
            breathe = 0.5 + 0.5 * math.sin(phase * 3.5)
            badge_color = blend(DARK_RED, RED, 0.65 + 0.35 * breathe)
            draw_rect(put, 26, 9, 21, 7, badge_color)
            write(put, 27, 10, "NICHT", WHITE)

        # Line 3: UMPARKEN! (35 px, centered at x=6)
        if phase >= 0.75:
            glow = 0.5 + 0.5 * math.sin((phase - 0.75) * 4.0)
            ump_color = blend(YELLOW, WHITE, 0.25 * glow)
            write(put, 6, 17, "UMPARKEN!", ump_color)

        return frame

    # ------------------------------------------------------------------
    # 9 x 110 RING DISPLAY (kleines Display)
    # ------------------------------------------------------------------
    def render_ring(self, t):
        if t < 4.8:
            return self._ring_plate(t)
        if t < 6.8:
            return self._ring_blocked(t - 4.8)
        if t < 9.5:
            return self._ring_pushing(t - 6.8)
        return self._ring_finale(t - 9.5)

    def _ring_plate(self, phase):
        """Act 1 on ring: No-parking sign + UMPARKEN! + Swiss plate CH 123456 (96px block < 110px)."""
        frame, put = self.canvas(BG_DARK)
        shift = int(phase * 18)
        # Top & bottom thin border
        draw_hazard_row(put, self.cols, 0, shift // 2)
        draw_hazard_row(put, self.cols, self.rows - 1, -shift // 2)

        base = (8 - shift) % self.cols
        # Mini no-parking sign (7x7 at y=1..7)
        draw_no_parking(put, base + 3, 4, radius=3)
        # UMPARKEN! (35 px)
        write(put, base + 9, 2, "UMPARKEN!", YELLOW)
        # Swiss license plate (46 x 7 at y=1..7)
        px = base + 48
        draw_rect(put, px, 1, 46, 7, PLATE_BG)
        draw_swiss_shield(put, px + 1, 2)
        write(put, px + 8, 2, "CH 123456", PLATE_INK)
        return frame

    def _ring_blocked(self, phase):
        """Act 2a on ring: Two symmetric copies of parked car + IM WEG!"""
        frame, put = self.canvas(BG_DARK)
        # Road on bottom row
        for x in range(self.cols):
            put(x, 8, YELLOW if (x // 4) % 2 == 0 else BG_CURB)

        blink = math.sin(phase * 2 * math.pi * 1.5) > 0
        text_col = YELLOW if int(phase * 2) % 2 == 0 else RED
        for offset in (3, 58):
            draw_no_parking(put, offset + 3, 4, radius=3)
            draw_small_car(put, offset + 9, 2, blink=blink)
            write(put, offset + 25, 2, "IM WEG!", text_col)
        return frame

    def _ring_pushing(self, phase):
        """Act 2b on ring: Two symmetric copies of person pushing car + SCHIEBEN -> RED X."""
        frame, put = self.canvas(BG_DARK)
        for x in range(self.cols):
            put(x, 8, YELLOW if (x // 4) % 2 == 0 else BG_CURB)

        effort = min(1.0, phase / 1.9)
        nudge = int(effort * 3.0)
        step = int(phase * 5)
        blink = math.sin(phase * 2 * math.pi * 1.5) > 0

        for offset in (2, 57):
            draw_pusher_small(put, offset + nudge, 3, step)
            if phase < 2.0 and step % 2 == 0:
                put(offset + nudge + 1, 1, SWEAT)
            draw_small_car(put, offset + 5 + nudge, 2, blink=blink)
            write(put, offset + 21, 2, "SCHIEBEN", WHITE if phase < 2.0 else RED)
            if phase >= 2.0:
                draw_red_x(put, offset + 10, 4, 3, thickness=0, color=RED)
        return frame

    def _ring_finale(self, phase):
        """Act 3 on ring: Zero-overlap scrolling 'SCHIEBEN HEISST NICHT UMPARKEN!' banner."""
        frame, put = self.canvas(BG_DARK)
        shift_border = int(phase * 6)
        draw_hazard_row(put, self.cols, 0, shift_border)
        draw_hazard_row(put, self.cols, self.rows - 1, -shift_border)

        # Virtual strip (148 px > 110 cols) so the full phrase never collides with itself.
        strip_len = 148
        scroll = int(phase * 24)

        def put_strip(vx, y, pixel):
            sx = (vx - scroll) % strip_len
            if 0 <= sx < self.cols and 1 <= y < self.rows - 1:
                frame[y][sx] = pixel

        # Phrase starts immediately visible at vx = 3
        breathe = 0.5 + 0.5 * math.sin(phase * 3.5)
        badge_color = blend(DARK_RED, RED, 0.65 + 0.35 * breathe)

        x = 3
        x = write(put_strip, x, 2, "SCHIEBEN", WHITE) + 2
        x = write(put_strip, x, 2, "HEISST", YELLOW) + 2
        # Red badge behind NICHT (width 19 + 2 padding = 21)
        for ry in range(1, 8):
            for rx in range(x - 1, x + 20):
                put_strip(rx, ry, badge_color)
        x = write(put_strip, x, 2, "NICHT", WHITE) + 3
        x = write(put_strip, x, 2, "UMPARKEN!", YELLOW) + 5
        # Mini car + red X icon between repeats
        draw_small_car(put_strip, x, 2, blink=False)
        draw_red_x(put_strip, x + 6, 4, 3, thickness=0, color=RED)
        return frame
