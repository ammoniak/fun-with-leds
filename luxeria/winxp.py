"""Windows XP boot error: iconic boot screen -> cascading error popups on Bliss -> BSOD (0x00007B).

Shown while a Windows XP / error-song / BSOD clip plays on the loudspeaker.
"""
import math

from luxeria.timetable import LETTERS, WHITE, YELLOW, write

WINXP_SECONDS = 12.0     # total loop duration (repeats cleanly while the song plays)
BOOT_END = 3.4           # 0.0 - 3.4 s: Windows XP boot logo + scrolling blue loading bar (freezes red!)
CASCADE_END = 8.0        # 3.4 - 8.0 s: Bliss desktop + cascading Luna error dialogs!
                         # 8.0 - 12.0 s: Classic Blue Screen of Death (STOP: 0x00007B BOOT ERR)

# Classic Windows XP Palette
BLACK = (0, 0, 0)
XP_RED = (235, 55, 25)
XP_GREEN = (105, 195, 25)
XP_BLUE = (25, 145, 245)
XP_YELLOW = (255, 195, 15)
XP_ORANGE = (255, 105, 15)
BAR_BORDER = (115, 120, 130)
BAR_BLUE_HI = (110, 185, 255)
BAR_BLUE_MID = (35, 105, 245)
BAR_RED_ERR = (230, 30, 25)

# Bliss Wallpaper & Luna UI
BLISS_SKY_TOP = (40, 130, 235)
BLISS_SKY_BOT = (135, 195, 250)
BLISS_HILL = (72, 175, 42)
BLISS_HILL_HI = (105, 200, 55)
LUNA_BAR = (28, 92, 215)
LUNA_START = (50, 165, 50)
DLG_TITLE = (20, 82, 215)
DLG_CLOSE = (225, 45, 35)
DLG_BODY = (222, 218, 205)
DLG_BORDER = (15, 55, 155)
DLG_TEXT = (30, 30, 38)

# Classic BSOD Blue (#0000AA boosted slightly for NeoPixels)
BSOD_BLUE = (0, 26, 178)
BSOD_HEADER = (195, 215, 255)

# Waving 4-color Windows XP Flag (13x11)
# R=Red, G=Green, B=Blue, Y=Yellow
XP_FLAG = [
    "..RRRR.......",
    ".RRRRR..GGG..",
    ".RRRRR.GGGGG.",
    "RRRRR..GGGGG.",
    "RRRR...GGGG..",
    ".............",
    ".BBBB..YYYY..",
    ".BBBBB.YYYYY.",
    "BBBBB..YYYYY.",
    "BBBB...YYYY..",
]
FLAG_COLS = {"R": XP_RED, "G": XP_GREEN, "B": XP_BLUE, "Y": XP_YELLOW}

# Bold 5x7 "XP" logo letters
XP_LETTERS = {
    "X": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
    "P": ["####.", "#...#", "####.", "#....", "#...."],
}

# Compact 5x5 Windows flag for the 9-row round ring display
RING_FLAG = [
    "RR.GG",
    "RR.GG",
    ".....",
    "BB.YY",
    "BB.YY",
]

# Cascading XP error popup positions on 24x48 (x, y) — classic diagonal freeze trail!
POPUPS = [
    (3, 2),
    (11, 5),
    (19, 8),
    (27, 11),
    (6, 9),
    (15, 3),
    (24, 6),
    (31, 2),
    (12, 11),
    (21, 4),
    (29, 9),
]


def _draw_xp_dialog(put, x0, y0, w=15, h=10):
    """Draw a classic Windows XP Luna critical-error dialog box at (x0, y0)."""
    for dy in range(h):
        for dx in range(w):
            px, py = x0 + dx, y0 + dy
            if dy == 0 or dy == h - 1 or dx == 0 or dx == w - 1:
                put(px, py, DLG_BORDER)
            elif dy in (1, 2):
                # Luna blue titlebar + red [X] close button in top-right!
                if dx >= w - 3:
                    put(px, py, DLG_CLOSE)
                else:
                    put(px, py, DLG_TITLE)
            else:
                put(px, py, DLG_BODY)

    # Tiny white x inside red close button
    put(x0 + w - 2, y0 + 1, WHITE)

    # Classic red circle critical error icon with white X on the left of the dialog body
    for iy in range(3):
        for ix in range(3):
            is_x = (ix == iy) or (ix + iy == 2)
            put(x0 + 2 + ix, y0 + 4 + iy, WHITE if is_x else DLG_CLOSE)

    # Simulated error text lines & OK button
    for lx in range(6, w - 2):
        if lx % 2 == 0 or lx < 10:
            put(x0 + lx, y0 + 4, DLG_TEXT)
        if lx < w - 3:
            put(x0 + lx, y0 + 6, (90, 90, 100))
    # Cute centered [OK] button outline at bottom
    for bx in range(6, 10):
        put(x0 + bx, y0 + 8, (140, 145, 160))


class WinXpScreen:
    """Windows XP boot screen -> error cascade -> BSOD (0x00007B) for square & round displays."""

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the clip started."""
        frame = [[BLACK] * self.cols for _ in range(self.rows)]

        def put(x, y, color):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = color

        now = into % WINXP_SECONDS
        if self.ring or self.rows < 24 or self.cols < 48:
            self.render_ring(put, now)
        else:
            self.render_square(put, now)
        return frame

    def render_square(self, put, now):
        # --- PHASE 1 (0.0 - 3.4 s): Classic Windows XP Black Boot Screen ---
        if now < BOOT_END:
            # 4-color waving XP flag (x=11..23, y=3..12)
            for gy, line in enumerate(XP_FLAG):
                for gx, c in enumerate(line):
                    if c != ".":
                        put(11 + gx, 3 + gy, FLAG_COLS[c])
            # Bold orange "XP" next to flag (x=27..37, y=6..10)
            for ch, cx in (("X", 27), ("P", 33)):
                for gy, line in enumerate(XP_LETTERS[ch]):
                    for gx, c in enumerate(line):
                        if c == "#":
                            put(cx + gx, 6 + gy, XP_ORANGE)

            # Iconic XP loading bar box (x=11..36, y=17..20)
            bx0, bx1, by0, by1 = 11, 36, 17, 20
            for x in range(bx0, bx1 + 1):
                put(x, by0, BAR_BORDER)
                put(x, by1, BAR_BORDER)
            for y in range(by0, by1 + 1):
                put(bx0, y, BAR_BORDER)
                put(bx1, y, BAR_BORDER)

            # 3 glowing blue blocks scrolling across the bar -> freezes & turns RED at t=2.75s!
            frozen = now >= 2.75
            inner_w = (bx1 - bx0 - 1)
            head = int((2.75 if frozen else now) * 24.0) % (inner_w + 9) - 9
            for b in range(3):
                sx = head + b * 3
                for dx in (0, 1):
                    px = bx0 + 1 + sx + dx
                    if bx0 < px < bx1:
                        col = BAR_RED_ERR if frozen else (BAR_BLUE_HI if dx == 1 else BAR_BLUE_MID)
                        put(px, by0 + 1, col)
                        put(px, by0 + 2, col)
            return

        # --- PHASE 2 (3.4 - 8.0 s): Bliss Wallpaper + Cascading XP Error Popups! ---
        if now < CASCADE_END:
            st = now - BOOT_END
            # Draw iconic Windows XP Bliss sky & green rolling hill
            for y in range(22):
                for x in range(self.cols):
                    hill_y = 13.5 + 2.4 * math.sin(x * 0.11 - 0.6)
                    if y >= hill_y:
                        put(x, y, BLISS_HILL_HI if y < hill_y + 1.4 else BLISS_HILL)
                    else:
                        t_sky = y / 15.0
                        put(x, y, (
                            int(BLISS_SKY_TOP[0] + (BLISS_SKY_BOT[0] - BLISS_SKY_TOP[0]) * t_sky),
                            int(BLISS_SKY_TOP[1] + (BLISS_SKY_BOT[1] - BLISS_SKY_TOP[1]) * t_sky),
                            int(BLISS_SKY_TOP[2] + (BLISS_SKY_BOT[2] - BLISS_SKY_TOP[2]) * t_sky),
                        ))
            # Fluffy white Bliss clouds
            for cx, cy in ((8, 3), (30, 4)):
                for dx in range(7):
                    put(cx + dx, cy, WHITE)
                for dx in range(1, 6):
                    put(cx + dx, cy - 1, WHITE)

            # Classic XP Luna Blue Taskbar + Green Start button (y=22..23)
            for y in (22, 23):
                for x in range(self.cols):
                    put(x, y, LUNA_START if x < 9 else LUNA_BAR)
            put(2, 22, WHITE)
            put(4, 22, WHITE)
            put(6, 22, WHITE)

            # Pop up cascading XP Error Dialogs rapidly (~2.6 popups/sec!)
            n_popups = min(len(POPUPS), 1 + int(st * 2.6))
            for i in range(n_popups):
                px, py = POPUPS[i]
                _draw_xp_dialog(put, px, py)
            return

        # --- PHASE 3 (8.0 - 12.0 s): Classic Blue Screen of Death (BSOD!) ---
        bt = now - CASCADE_END
        for y in range(self.rows):
            for x in range(self.cols):
                put(x, y, BSOD_BLUE)

        # Classic centered BSOD "WINDOWS" header pill & iconic XP boot error code 0x00007B!
        for x in range(8, 39):
            for y in range(1, 8):
                put(x, y, BSOD_HEADER)
        write(put, 10, 2, "WINDOWS", BSOD_BLUE)

        write(put, 8, 10, "0X00007B", WHITE)
        write(put, 8, 17, "BOOT ERR", YELLOW)
        # Calm blinking white terminal cursor at bottom-right of BOOT ERR
        if int(bt * 2.0) % 2 == 0:
            for cx in range(41, 44):
                put(cx, 21, WHITE)

    def render_ring(self, put, now):
        """Matching 9x110 ring sequence: XP boot bar -> cascading error boxes -> BSOD scroll."""
        top = max(1, (self.rows - 5) // 2)

        if now < BOOT_END:
            # Two 4-color flags + "XP" + racing blue loading segments around the ring
            for base in (12, 67):
                for gy, line in enumerate(RING_FLAG):
                    for gx, c in enumerate(line):
                        if c != ".":
                            put(base + gx, top + gy, FLAG_COLS[c])
                write(put, base + 7, top, "XP", XP_ORANGE)
            frozen = now >= 2.75
            head = int((2.75 if frozen else now) * 32.0) % self.cols
            col = BAR_RED_ERR if frozen else BAR_BLUE_HI
            for k in range(3):
                for dx in range(3):
                    put(head + k * 5 + dx, self.rows - 1, col)
            return

        if now < CASCADE_END:
            st = now - BOOT_END
            for y in range(self.rows):
                for x in range(self.cols):
                    put(x, y, LUNA_BAR if y == self.rows - 1 else (BLISS_HILL if y >= self.rows - 3 else BLISS_SKY_TOP))
            n_err = min(10, 1 + int(st * 2.5))
            for i in range(n_err):
                ex = (i * 11 + 3) % self.cols
                for dy in range(5):
                    for dx in range(8):
                        put(ex + dx, 1 + dy, DLG_TITLE if dy == 0 else DLG_BODY)
                put(ex + 6, 1, DLG_CLOSE)
                for d in range(3):
                    put(ex + 2 + d, 2 + d, DLG_CLOSE)
                    put(ex + 4 - d, 2 + d, DLG_CLOSE)
            return

        # BSOD scrolling smoothly around the 110-col ring (~96 px text -> clean 14 px gap!)
        for y in range(self.rows):
            for x in range(self.cols):
                put(x, y, BSOD_BLUE)
        shift = int((now - CASCADE_END) * 12)
        x1 = write(put, -shift, top, "BSOD 0X00007B ", YELLOW)
        write(put, x1, top, "XP BOOT ERR", WHITE)
