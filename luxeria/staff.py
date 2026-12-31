"""Staff shortage ("Ursache: mangelndes Personal"): an empty parked train whose driver strolls off on break.

Shown while a staff-shortage announcement plays. On the round display a blue delay ticker
scrolls "URSACHE: MANGELNDES PERSONAL" alongside the empty locomotive and strolling driver.
"""
import math

from luxeria.timetable import (
    BLUE,
    BODY,
    DARK_BLUE,
    EDGE,
    GLASS,
    NIGHT,
    PLATFORM,
    RAIL,
    RED,
    ROOF,
    WHEEL,
    WHITE,
    YELLOW,
    write,
)

STAFF_SECONDS = 9.0      # length of one story loop
DRIVER_LEAVE = 1.6       # seconds: driver steps out and strolls off with a coffee cup
TUMBLE_START = 5.4       # seconds: lonely tumbleweed rolls across the empty platform

# Colors
SKIN = (255, 195, 150)
UNIFORM = (25, 70, 175)
CAP_RED = (230, 25, 25)
COFFEE = (240, 235, 220)
STEAM = (195, 210, 230)
TUMBLE = (175, 130, 65)
PASS_A = (60, 175, 120)
PASS_B = (205, 95, 165)
DIM_YELLOW = (110, 85, 20)
BANNER_RED = (200, 18, 22)

# Train driver (7x11) wearing iconic red railway cap, blue uniform, holding a steaming coffee cup!
DRIVER_WALK = [[
    ".RRRRR.",  # red railway cap
    "..SSS..",  # face
    "..UUU..",  # blue uniform
    "C.UUU..",  # coffee cup held out front!
    "C.UUU.S",  # arm swinging behind
    "..UUU..",
    "..UUU..",
    "..U.U..",
    ".U...U.",
    "K.....K",
], [
    ".RRRRR.",
    "..SSS..",
    "..UUU..",
    "C.UUU..",
    "C.UUU..",
    "..UUU..",
    "..UUU..",
    "...U...",
    "..U.U..",
    "..K.K..",
]]
DRIVER_COLS = {"R": CAP_RED, "S": SKIN, "U": UNIFORM, "C": COFFEE, "K": (25, 25, 32)}

# Tiny impatient passenger on the platform (4x7)
PASSENGER = [
    ".SS.",
    ".SS.",
    "CCCC",
    ".CC.",
    ".CC.",
    ".PP.",
    "K..K",
]

# Rolling pixel tumbleweed (4x4, 2 rotation frames)
TUMBLEWEED = [[
    ".##.",
    "#.#.",
    ".#.#",
    ".##.",
], [
    ".##.",
    ".#.#",
    "#.#.",
    ".##.",
]]

TICKER_TEXT = "URSACHE: MANGELNDES PERSONAL   AUSFALL!   "


def _draw_locomotive(put, x0, y0, headlight_on, cab_empty, t):
    """Parked red SBB/DB locomotive (26 wide x 9 tall) facing left at (x0, y0)."""
    for v in range(9):
        for u in range(26):
            # Sloped front nose
            if u < max(0, 3 - v):
                continue
            if v == 8:  # wheels
                if u in (3, 4, 8, 9, 17, 18, 22, 23):
                    put(x0 + u, y0 + v, WHEEL)
                continue
            if v == 0:  # roof + lowered pantograph
                put(x0 + u, y0 + v, ROOF)
                continue
            # Empty driver cab window at front (u=3..7, v=2..4)
            if 3 <= u <= 7 and 2 <= v <= 4:
                if cab_empty:
                    # Dim dark glass with subtle empty seat silhouette
                    col = (30, 38, 62) if (u == 6 and v == 4) else GLASS
                else:
                    # Driver still sitting inside before stepping out!
                    col = CAP_RED if (u in (5, 6) and v == 2) else (SKIN if (u in (5, 6) and v == 3) else (UNIFORM if (u in (5, 6) and v == 4) else GLASS))
                put(x0 + u, y0 + v, col)
                continue
            # Headlight at front nose
            if v == 6 and u in (0, 1):
                put(x0 + u, y0 + v, YELLOW if headlight_on else DIM_YELLOW)
                continue
            # White Swiss/DB stripe & side grill
            if v == 5 and 2 <= u <= 24:
                put(x0 + u, y0 + v, WHITE)
                continue
            if 12 <= u <= 21 and v in (2, 3):
                put(x0 + u, y0 + v, (150, 15, 22) if (u % 2 == 0) else RED)
                continue
            put(x0 + u, y0 + v, RED)

    # Subtle headlight glow on rails while on
    if headlight_on:
        for dx in range(1, 5):
            put(x0 - dx, y0 + 6, (90, 75, 20) if dx < 3 else (45, 38, 12))


def _draw_driver(put, x, y, step, t):
    sprite = DRIVER_WALK[step % 2]
    for gy, line in enumerate(sprite):
        for gx, c in enumerate(line):
            if c != ".":
                put(x + gx, y + gy, DRIVER_COLS[c])
    # Rising coffee steam above cup at (x, y+2)
    sy = y + 2 - (int(t * 5) % 2)
    put(x, sy, STEAM)
    put(x + (1 if int(t * 5) % 2 else 0), sy - 1, (110, 125, 145))


class StaffScreen:
    """Animated "Ursache: mangelndes Personal" scene on both square and round displays."""

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the announcement began."""
        frame = [[NIGHT] * self.cols for _ in range(self.rows)]

        def put(x, y, color):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = color

        if self.ring or self.rows < 24 or self.cols < 48:
            self.ring_banner(put, into)
        else:
            self.story(put, into % STAFF_SECONDS)
        return frame

    def story(self, put, now):
        # 1. Top SBB-Blue delay ticker banner (y=0..6) scrolling "URSACHE: MANGELNDES PERSONAL   +99 MIN"
        for y in range(7):
            for x in range(self.cols):
                put(x, y, DARK_BLUE if y in (0, 6) else BLUE)

        # Smooth steady left scroll (16 px/s) across the 48-col blue station sign!
        span = len(TICKER_TEXT) * 4
        shift = int(now * 16.0) % span
        for rep in (0, 1):
            tx = rep * span - shift
            # Highlight "AUSFALL!" in bright warning yellow, rest in crisp white
            prefix = "URSACHE: MANGELNDES PERSONAL   "
            x_after = write(put, tx, 1, prefix, WHITE)
            write(put, x_after, 1, "AUSFALL!", YELLOW)

        # 2. Platform & rails (y=20..23)
        for x in range(self.cols):
            put(x, 20, EDGE)
            put(x, 21, PLATFORM)
            put(x, 22, PLATFORM)
            put(x, 23, RAIL)

        # 3. Parked Red Locomotive (x=22..47, y=11..19) — going nowhere!
        cab_empty = now >= DRIVER_LEAVE
        # Headlight sputters and goes dim once the driver has walked off
        if now < 5.0:
            headlight = True
        elif now < 5.7:
            headlight = int(now * 8) % 2 == 0
        else:
            headlight = False
        _draw_locomotive(put, 22, 11, headlight_on=headlight, cab_empty=cab_empty, t=now)

        # Floating "?" above the empty driver cab once driver leaves, then sleepy "Z"
        if 2.2 <= now < 6.4:
            q_y = 8 - (1 if int(now * 3) % 2 == 0 else 0)
            write(put, 26, q_y, "?", YELLOW)
        elif now >= 6.4:
            # Tiny floating "Z" drifting up from the sleeping locomotive
            z_phase = (now - 6.4) % 1.4
            zy = 10 - int(z_phase * 2.5)
            zx = 26 + int(math.sin(z_phase * 4.0))
            for dx, dy in ((0, 0), (1, 0), (2, 0), (1, 1), (0, 2), (1, 2), (2, 2)):
                put(zx + dx, zy + dy, (130, 175, 255))

        # 4. Waiting passenger on left edge of platform (x=2..5, tapping foot impatiently!)
        tap = 1 if int(now * 4) % 2 == 0 else 0
        p_cols = {"S": SKIN, "C": PASS_A, "P": (60, 65, 85), "K": (20, 20, 26)}
        for gy, line in enumerate(PASSENGER):
            for gx, c in enumerate(line):
                if c != ".":
                    oy = -1 if (gy == 6 and gx == 3 and tap) else 0
                    put(2 + gx, 13 + gy + oy, p_cols[c])
        # Tiny waiting speech dot / exclamation when driver walks right past!
        if 2.8 <= now < 5.2 and int(now * 4) % 2 == 0:
            write(put, 4, 8, "!", BANNER_RED)

        # 5. Train driver walks lazily AWAY from the locomotive to the left with steaming coffee!
        if DRIVER_LEAVE <= now < 5.6:
            walk_t = now - DRIVER_LEAVE
            dx = 16 - round(walk_t * 7.0)
            step = int(walk_t * 5.0) % 2
            _draw_driver(put, dx, 10, step, now)

        # 6. Lonely pixel tumbleweed rolls slowly across the empty platform after driver is gone!
        if now >= TUMBLE_START:
            tw_t = now - TUMBLE_START
            tx = 22 - round(tw_t * 6.5)
            bounce = -1 if int(tw_t * 5) % 2 == 0 else 0
            tw = TUMBLEWEED[int(tw_t * 6) % 2]
            for gy, line in enumerate(tw):
                for gx, c in enumerate(line):
                    if c == "#":
                        put(tx + gx, 16 + gy + bounce, TUMBLE)

    def ring_banner(self, put, into):
        """Blue SBB delay ticker scrolling "URSACHE: MANGELNDES PERSONAL" around the 9x110 ring."""
        for y in range(self.rows):
            for x in range(self.cols):
                put(x, y, DARK_BLUE if y in (0, self.rows - 1) else BLUE)

        # Red warning accent stripe on top & bottom
        for x in range(0, self.cols, 6):
            for dx in range(3):
                put(x + dx, 0, BANNER_RED)
                put(x + dx, self.rows - 1, BANNER_RED)

        top = max(1, (self.rows - 5) // 2)
        shift = int(into * 12)  # 12 px/s divides 24 fps evenly
        # Fits cleanly within 110 cols (92 px -> 18 px gap around the ring!)
        x0 = -shift
        x1 = write(put, x0, top, "KEIN PERSONAL! ", WHITE)
        write(put, x1, top, "AUSFALL!", YELLOW)
