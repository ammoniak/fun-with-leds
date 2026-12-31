"""Döner mit allem? Alem heute nicht da!

A rotating Döner kebab spit in a cozy Imbissbude where the chef shrugs at Alem's empty station.
Shown while a Döner / Alem clip plays on the loudspeaker.
"""
import math

from luxeria.timetable import WHITE, YELLOW, write

DOENER_SECONDS = 9.0     # length of one comedy skit loop
SHRUG_AT = 2.8           # seconds: punchline hits ("ALEM NICHT DA!") and chef shrugs

# Warm Döner-Imbiss palette
BG_WALL = (22, 10, 12)
TILE_ALT = (30, 14, 16)
SIGN_RED = (185, 16, 18)
SIGN_DARK = (115, 8, 12)
COUNTER = (155, 160, 170)
COUNTER_DARK = (95, 100, 110)
METAL = (180, 185, 195)
GRILL_HOT = (255, 85, 15)
GRILL_GLOW = (255, 155, 35)
MEAT_DARK = (118, 56, 20)
MEAT_MID = (165, 86, 32)
MEAT_CRISPY = (210, 125, 48)
BREAD = (235, 185, 95)
LETTUCE = (55, 195, 65)
TOMATO = (235, 35, 40)
SAUCE = (245, 245, 235)
SKIN = (255, 196, 150)
HAIR = (45, 28, 18)
APRON = (235, 235, 240)
SHIRT = (40, 120, 185)
RED_X = (230, 28, 32)

# Stuffed Döner Fladenbrot icon (7x6)
DOENER_PITA = [
    "..GGG..",
    ".GTTTG.",
    "BMMMMMB",
    "BSMMMSB",
    ".BBBBB.",
    "..BBB..",
]
PITA_COLS = {"B": BREAD, "M": MEAT_MID, "G": LETTUCE, "T": TOMATO, "S": SAUCE}

# Chef holding Döner (pose 0) vs Shrugging helplessly (pose 1 & 2) — 9x12
CHEF_HOLD = [
    "..WWWWW..",  # chef cap
    "..HHHHH..",  # hair
    "..SKSKS..",  # face + eyes
    "...SSS...",
    "..SSSSS..",  # smile
    "..AAAAA..",  # white apron
    ".SAAAAAS.",  # arms
    ".SAAAAAS.",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
]
CHEF_SHRUG_UP = [
    "..WWWWW..",
    "..HHHHH..",
    "..SKSKS..",
    "...SSS...",
    "S..SSS..S",  # both hands raised up shrugging!
    "S.AAAAA.S",
    ".SAAAAAS.",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
]
CHEF_SHRUG_MID = [
    "..WWWWW..",
    "..HHHHH..",
    "..SKSKS..",
    "...SSS...",
    "...SSS...",
    "S.AAAAA.S",
    "S.AAAAA.S",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
    "..AAAAA..",
]
CHEF_COLS = {"W": WHITE, "H": HAIR, "S": SKIN, "K": (20, 16, 18), "A": APRON}

# Empty hanging apron / Alem's empty spot sign on right wall
EMPTY_HOOK = [
    "..M..",
    ".MMM.",
    "WWWWW",
    ".WWW.",
    ".WWW.",
    ".WWW.",
]
HOOK_COLS = {"M": METAL, "W": (145, 150, 160)}

BANNER_MSG = "MIT ALLEM?   ALEM HEUTE NICHT DA!   "


def _draw_spit(put, x0, y0, t):
    """Draw spinning vertical Döner kebab spit (11 wide x 13 tall) with glowing grill behind it."""
    # Glowing vertical grill heater on left side (x0..x0+1)
    pulse = 0.75 + 0.25 * math.sin(t * 7.0)
    hot = (int(GRILL_HOT[0] * pulse), int(GRILL_HOT[1] * pulse), int(GRILL_HOT[2] * pulse))
    glow = (int(GRILL_GLOW[0] * pulse), int(GRILL_GLOW[1] * pulse), int(GRILL_GLOW[2] * pulse))
    for v in range(1, 12):
        put(x0, y0 + v, hot if v % 2 == 0 else glow)
        put(x0 + 1, y0 + v, (95, 32, 12))

    # Top metal hood & skewer pin
    for u in range(2, 11):
        put(x0 + u, y0, METAL)
    put(x0 + 6, y0 + 1, METAL)

    # Rotating cone of Döner meat (rows v=2..10, tapering cleanly downward!)
    spin = int(t * 10.0)
    widths = (7, 7, 7, 7, 5, 5, 5, 3, 3)  # classic inverted-cone Döner silhouette
    for idx, w in enumerate(widths):
        v = 2 + idx
        half = w // 2
        for dx in range(-half, half + 1):
            # Animated rotating sear lines moving smoothly left->right across the meat!
            phase = (dx + spin + (idx % 2) * 2) % 4
            if dx == -half:
                col = MEAT_CRISPY  # crispy grill-facing edge!
            elif phase == 0:
                col = MEAT_DARK
            elif phase == 2:
                col = MEAT_CRISPY
            else:
                col = MEAT_MID
            put(x0 + 6 + dx, y0 + v, col)

    # Skewer bottom & silver drip tray
    put(x0 + 6, y0 + 11, METAL)
    for u in range(3, 10):
        put(x0 + u, y0 + 12, COUNTER)


class DoenerScreen:
    """Animated "Döner mit allem? Alem heute nicht da!" scene on both square and round displays."""

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the clip started."""
        frame = [[BG_WALL] * self.cols for _ in range(self.rows)]

        def put(x, y, color):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = color

        if self.ring or self.rows < 24 or self.cols < 48:
            self.ring_banner(put, into)
        else:
            self.story(put, into % DOENER_SECONDS)
        return frame

    def story(self, put, now):
        # 1. Subtle warm tiled Imbiss wall
        for y in range(7, 20):
            for x in range(self.cols):
                if (x // 3 + y // 3) % 2 == 0:
                    put(x, y, TILE_ALT)

        # 2. Glowing red Imbiss signboard at top (y=0..6)
        for y in range(7):
            for x in range(self.cols):
                put(x, y, SIGN_DARK if y in (0, 6) else SIGN_RED)

        if now < SHRUG_AT:
            # Clean static question right as the clip begins: "MIT ALLEM?"
            write(put, 4, 1, "MIT ALLEM?", YELLOW)
        else:
            # Smoothly scroll the punchline: "ALEM HEUTE NICHT DA!"
            st = now - SHRUG_AT
            msg = "ALEM HEUTE NICHT DA!   "
            span = len(msg) * 4
            shift = int(st * 18.0) % span
            for rep in (0, 1):
                write(put, 6 + rep * span - shift, 1, "ALEM ", YELLOW)
                write(put, 6 + rep * span - shift + 20, 1, "HEUTE NICHT DA!", WHITE)

        # 3. Rotating Döner Kebab Spit on the left (x=2..12, y=7..19)
        _draw_spit(put, 2, 7, now)

        # 4. Friendly Dönermann behind counter (x=18..26, y=8..19)
        if now < SHRUG_AT:
            chef = CHEF_HOLD
        else:
            chef = CHEF_SHRUG_UP if (int(now * 4.5) % 2 == 0) else CHEF_SHRUG_MID
        for gy, line in enumerate(chef):
            for gx, c in enumerate(line):
                if c != ".":
                    put(18 + gx, 8 + gy, CHEF_COLS[c])

        # 5. Stainless Imbiss counter along bottom (y=20..23)
        for x in range(self.cols):
            put(x, 20, METAL)
            put(x, 21, COUNTER)
            put(x, 22, COUNTER_DARK)
            put(x, 23, COUNTER_DARK)

        # Delicious stuffed Döner pita sitting proudly on the counter!
        pita_bob = -1 if (now < SHRUG_AT and int(now * 4) % 2 == 0) else 0
        for gy, line in enumerate(DOENER_PITA):
            for gx, c in enumerate(line):
                if c != ".":
                    put(28 + gx, 15 + gy + pita_bob, PITA_COLS[c])

        # 6. Right side (x=37..46): Alem's empty station — hanging apron + pulsing "?" / red "X"
        for gy, line in enumerate(EMPTY_HOOK):
            for gx, c in enumerate(line):
                if c != ".":
                    put(40 + gx, 13 + gy, HOOK_COLS[c])
        if now >= SHRUG_AT:
            if int(now * 2.5) % 2 == 0:
                write(put, 41, 8, "?", YELLOW)
            else:
                # Big red X showing Alem is off today!
                for d in range(5):
                    put(40 + d, 8 + d, RED_X)
                    put(44 - d, 8 + d, RED_X)

    def ring_banner(self, put, into):
        """Warm glowing Döner-Imbiss ticker scrolling around the 9x110 ring display."""
        for y in range(self.rows):
            for x in range(self.cols):
                put(x, y, SIGN_DARK if y in (0, self.rows - 1) else SIGN_RED)

        top = max(1, (self.rows - 5) // 2)
        shift = int(into * 12)  # exact divisor of 24 fps
        # Width = "MIT ALLEM? ALEM NICHT DA!" = 25 chars * 4 = 100 px < 110 cols (clean 10 px gap!)
        x0 = -shift
        x1 = write(put, x0, top, "MIT ALLEM? ", YELLOW)
        write(put, x1, top, "ALEM NICHT DA!", WHITE)
