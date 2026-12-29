"""Döner Orbit: a cat with a flying snack stand collects vegetables in space, slices a giant spit with a laser
and feeds a hungry monster, which burps "40C3".

One 20 second story for every display: draw(surface, t) only needs a surface with w, h and
rect(x, y, w, h, color). The layout follows from its size: "wide" (48 x 24), "ring" (9 rows) or "tall" (HDMI).
Used by backgrounds/99_doener_orbit.py and hdmi-display/40c3_display.py.
"""
import math
import random

DURATION = 20.0
FLY, SPIT, SERVE, EATEN, BURP, DONE = 3.2, 9.0, 13.0, 15.2, 16.4, 18.0  # seconds into the story

GREEN, TEAL, PINK, AMBER = (117, 215, 75), (19, 210, 195), (245, 85, 158), (255, 190, 55)
CREAM, WHITE, SPACE = (255, 240, 205), (255, 255, 255), (8, 6, 26)
MEAT = [(150, 82, 40), (188, 108, 52), (118, 60, 30), (208, 132, 66)]
COLORS = {"P": PINK, "W": CREAM, "G": (150, 160, 190), "N": (34, 30, 66), "O": (245, 135, 45), "K": (15, 12, 24),
          "R": (228, 52, 52), "D": (170, 95, 45), "C": (60, 84, 170), "Y": AMBER, "T": TEAL, "L": (110, 210, 70),
          "H": (255, 130, 110), "V": (214, 170, 225), "B": (226, 170, 96), "S": (70, 150, 50)}

STAND = [".......T.......",
         ".......G.......",
         ".PPWWPPWWPPWWP.",
         "PPPWWPPWWPPWWPP",
         ".GNONNNONNNGNG.",
         ".GNOOOOONNDDDG.",
         ".GNOKOKONNDDDG.",
         ".GNOOROONNNDNG.",
         ".GGGGGGGGGGGGG.",
         ".CCCYCCCYCCCYC.",
         "..CCCCCCCCCCC.."]
STAND_SMALL = ["PWWPPWWPP",
               "GONONNDDG",
               "GOOONNDDG",
               "GKOKNNDDG",
               "GCCCCCCCG",
               ".CCYCYCC."]
VEGETABLES = [[".RRR.", "RHRHR", "RRHRR", "RHRHR", ".RRR."],   # tomato, onion, lettuce, pickle, chili
              [".VVV.", "V...V", "V...V", "V...V", ".VVV."],
              ["L.L.L", "LLSLL", ".LSL.", "LLSLL", ".L.L."],
              [".SSS.", "SLLLS", "SLWLS", "SLLLS", ".SSS."],
              ["...SS", "..RR.", ".RR..", "RR...", "R...."]]
VEGETABLES_SMALL = [["RRR", "RHR", "RRR"], ["VVV", "V.V", "VVV"], ["L.L", "LSL", ".L."], ["SLS", "LWL", "SLS"], ["..S", ".R.", "R.."]]
SANDWICH = ["..L.R.V..", ".LRLVLRL.", "BDDRDDLDB", "BBDDDDDBB", ".BBBBBBB.", "..BBBBB.."]
SANDWICH_SMALL = ["LRLVL", "BDDDB", ".BBB."]

FONT = {"D": ["##.", "#.#", "#.#", "#.#", "##."], "O": ["###", "#.#", "#.#", "#.#", "###"],
        "N": ["##.", "#.#", "#.#", "#.#", "#.#"], "E": ["###", "#..", "##.", "#..", "###"],
        "R": ["##.", "#.#", "##.", "#.#", "#.#"], "B": ["##.", "#.#", "##.", "#.#", "##."],
        "I": ["###", ".#.", ".#.", ".#.", "###"], "T": ["###", ".#.", ".#.", ".#.", ".#."],
        "Ö": ["#.#", "...", "###", "#.#", "#.#", "#.#", "###"]}
BIG = {"4": ["....###", "...####", "..##.##", ".##..##", "##...##", "#######", "#######", ".....##", ".....##", ".....##"],
       "0": [".#####.", "#######", "##...##", "##..###", "##.#.##", "###..##", "##...##", "##...##", "#######", ".#####."],
       "C": [".#####.", "#######", "##...##", "##.....", "##.....", "##.....", "##.....", "##...##", "#######", ".#####."],
       "3": [".#####.", "#######", "##...##", ".....##", "..####.", "..####.", ".....##", "##...##", "#######", ".#####."]}
SMALL = {"4": ["...##", "..###", ".#.##", "#..##", "#####", "...##", "...##"],
         "0": [".###.", "##.##", "##.##", "##.##", "##.##", "##.##", ".###."],
         "C": [".####", "##...", "##...", "##...", "##...", "##...", ".####"],
         "3": ["####.", "...##", "...##", ".###.", "...##", "...##", "####."]}


def ease(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return (int(a[0] + (b[0] - a[0]) * k), int(a[1] + (b[1] - a[1]) * k), int(a[2] + (b[2] - a[2]) * k))


def scale3x(rows):
    """Three times as big with rounded diagonals (the Scale3x rule), for the HDMI display."""
    height, width = len(rows), len(rows[0])
    at = lambda y, x: rows[min(height - 1, max(0, y))][min(width - 1, max(0, x))]
    out = []
    for y in range(height):
        lines = ["", "", ""]
        for x in range(width):
            a, b, c, d, e, f, g, h, i = (at(y + j, x + k) for j in (-1, 0, 1) for k in (-1, 0, 1))
            if b != h and d != f:
                lines[0] += (d if d == b else e) + (b if d == b and e != c or b == f and e != a else e) + (f if b == f else e)
                lines[1] += (d if d == b and e != g or d == h and e != a else e) + e + (f if b == f and e != i or h == f and e != c else e)
                lines[2] += (d if d == h else e) + (h if d == h and e != i or h == f and e != g else e) + (f if h == f else e)
            else:
                lines = [line + e * 3 for line in lines]
        out += lines
    return out


class Story:
    """The layout and everything random, for one size of display."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.tall, self.ring = h > w, h < 12
        rng = random.Random(40)
        if self.tall:
            self.stand, self.vegetables, self.sandwich = scale3x(STAND), [scale3x(v) for v in VEGETABLES], scale3x(SANDWICH)
            self.home, self.sway = (w / 2, h * 0.76), (w * 0.17, h * 0.03)
            self.spit = w / 2, h * 0.30, w * 0.56, h * 0.40         # center, width, height
            self.monster_at, self.radius = (w / 2, h * 0.30), w * 0.37
            self.monster_end, self.logo_at, self.logo_scale = (w / 2, h * 0.60), (w / 2, h * 0.20), 2
        elif self.ring:
            self.stand, self.vegetables, self.sandwich = STAND_SMALL, VEGETABLES_SMALL, SANDWICH_SMALL
            self.home, self.sway = (8, 4), (2, 1.2)
            self.spit = 42, 4.5, 11, 9
            self.monster_at, self.radius = (42, 4), 4
            self.monster_end, self.logo_at, self.logo_scale = (48, 4), (29, 4), 1
        else:
            self.stand, self.vegetables, self.sandwich = STAND, VEGETABLES, SANDWICH
            self.home, self.sway = (10, 11), (2, 4)
            self.spit = 38, 12, 15, 22
            self.monster_at, self.radius = (36, 12), 9.5
            self.monster_end, self.logo_at, self.logo_scale = (w / 2, h + 2), (w / 2, 7), 1
        self.stars = [(rng.random() * w, rng.random() * h, rng.choice((0.35, 0.6, 1.0)), rng.random() * 6)
                      for _ in range(max(14, w * h // 130))]
        self.catches = [(4.6 + i * 0.85, i, rng.uniform(-1, 1)) for i in range(5)]
        self.shavings = [(SPIT + 1 + rng.random() * 2.6, rng.uniform(-1, 1), rng.uniform(-1, 1), rng.randrange(4))
                         for _ in range(60 if self.tall else 16)]
        self.logo = []
        glyphs, color_of = SMALL if self.ring else BIG, (GREEN, TEAL, PINK, AMBER)
        s = self.logo_scale
        width = sum(len(glyphs[c][0]) + 1 for c in "40C3") - 1
        left, top = round(self.logo_at[0] - width * s / 2), round(self.logo_at[1] - len(glyphs["4"]) * s / 2)
        for c, color in zip("40C3", color_of):
            for y, line in enumerate(glyphs[c]):
                self.logo += [(left + x * s, top + y * s, color, rng.random() * 0.6, rng.uniform(-1, 1))
                              for x, lit in enumerate(line) if lit == "#"]
            left += (len(glyphs[c][0]) + 1) * s

    # --- where things are ---

    def stand_at(self, t):
        x, y = self.home
        weight = ease((t - FLY) / 1.2) * (1 - 0.75 * ease((t - SPIT + 0.5) / 1.0))
        x += self.sway[0] * math.sin((t - FLY) * 1.9) * weight
        y += self.sway[1] * math.sin((t - FLY) * 2.6) * weight
        away = 1 - ease((t - FLY + 0.4) / 1.4)                     # flies in from below or from the left
        if self.tall:
            return x, y + away * self.h * 0.4 + ease((t - BURP) / 1.5) * self.h * 0.10
        x -= away * 30
        if not self.ring:
            x -= ease((t - EATEN) / 1.2) * 30                      # makes room for the letters
        return x, y

    def monster_center(self, t):
        x, y = self.monster_at
        k = 1 - ease((t - SERVE + 0.3) / 1.2)
        x, y = (x, y - k * self.h * 0.6) if self.tall else (x + k * (30 if self.ring else 26), y)
        k = ease((t - BURP - 0.5) / 1.2)
        return x + (self.monster_end[0] - x) * k, y + (self.monster_end[1] - y) * k

    # --- drawing ---

    def sprite(self, s, rows, cx, cy, flash=0.0):
        left, top = round(cx - len(rows[0]) / 2), round(cy - len(rows) / 2)
        for y, line in enumerate(rows):
            x = 0
            while x < len(line):                                   # runs of one color as one rectangle
                end = x + 1
                while end < len(line) and line[end] == line[x]:
                    end += 1
                if line[x] != ".":
                    s.rect(left + x, top + y, end - x, 1, mix(COLORS[line[x]], WHITE, flash))
                x = end

    def disc(self, s, cx, cy, r, color, squash=1.0):
        height = r * squash
        for y in range(math.ceil(cy - height), math.floor(cy + height) + 1):
            half = r * math.sqrt(max(0.0, 1 - ((y - cy) / height) ** 2)) if height else 0
            left, right = math.ceil(cx - half), math.floor(cx + half)
            if right >= left:
                s.rect(left, y, right - left + 1, 1, color)

    def backdrop(self, s, t):
        for y in range(self.h):
            k = y / self.h
            s.rect(0, y, self.w, 1, mix((6, 5, 22), (44, 12, 62), k * 1.7) if k < 0.6 else mix((44, 12, 62), (14, 44, 74), (k - 0.6) * 2.5))
        if self.tall:                                              # an onion planet and a tomato moon drift by
            y = self.h * 0.12 + t * 5
            for i, color in enumerate(((120, 80, 140), (150, 108, 170), (120, 80, 140), (172, 132, 190))):
                self.disc(s, self.w * 0.93, y, 15 - i * 4, color)
            self.disc(s, self.w * 0.07, self.h * 0.50 + t * 3, 8, (130, 38, 52))
            self.disc(s, self.w * 0.07 - 2, self.h * 0.50 + t * 3 - 2, 3, (170, 60, 64))
        warp = 1 + 5 * (1 - ease(t / 2.5)) + 1.5 * ease((t - FLY) / 1) * (1 - ease((t - SPIT) / 1))
        travel = 4 * t + 12 * (1 - (1 - min(1, t / 2.5)) ** 2) + 9 * max(0.0, min(t, SPIT) - FLY)
        for x, y, depth, phase in self.stars:
            color = mix((40, 26, 70), CREAM, depth * (0.65 + 0.35 * math.sin(t * 3 + phase)))
            length = max(1, round(warp * depth * (1.6 if self.tall else 0.8)))
            if self.tall:
                s.rect(x, (y + travel * depth * 3) % self.h, 1, length, color)
            else:
                s.rect((x - travel * depth) % self.w, y, length, 1, color)

    def title(self, s, t):
        if self.tall:
            lines = [("DÖNER", 4, self.h * 0.36), ("ORBIT", 4, self.h * 0.36 + 28)]
        elif self.ring:
            lines = [("DÖNER ORBIT", 1, 7)]
        else:
            lines = [("DÖNER", 2, 15), ("ORBIT", 1, 22)]
        number = 0
        for text, size, bottom in lines:
            left = round((self.w - (len(text) * 4 - 1) * size) / 2)
            for i, c in enumerate(text):
                if c != " ":
                    into = t - 0.25 - number * 0.13
                    drop = (1 - ease(into / 0.3)) - 0.18 * math.sin(math.pi * max(0, min(1, (into - 0.3) / 0.25)))
                    leave = max(0.0, t - 2.7 - number * 0.03)
                    shift = -drop * self.h + leave * leave * self.h * 5
                    color = (PINK, AMBER, TEAL, GREEN)[number % 4]
                    rows = FONT[c]
                    top = round(bottom + shift) - len(rows) * size
                    for dark in ((True, False) if size > 1 else (False,)):
                        for y, line in enumerate(rows):
                            for x, lit in enumerate(line):
                                if lit == "#":
                                    s.rect(left + (i * 4 + x) * size + dark, top + y * size + dark, size, size,
                                           mix(color, SPACE, 0.7) if dark else mix(color, WHITE, 0.5 - 2 * abs(into - 0.5)))
                    number += 1

    def flames(self, s, t):
        x, y = self.stand_at(t)
        unit = 3 if self.tall else 1
        bottom = round(y - len(self.stand) / 2) + len(self.stand)
        for side in (-1, 1):
            place = round(x + side * len(self.stand[0]) * 0.27)
            length = round(unit * (1.5 + 1.2 * math.sin(t * 31 + side)))
            s.rect(place - unit // 2 - 1, bottom, unit + 1, max(1, length), (245, 110, 40))
            s.rect(place - unit // 2, bottom, unit, max(1, length // 2), (255, 225, 120))

    def draw_vegetables(self, s, t):
        reach = self.h * 0.8 if self.tall else self.w
        for when, kind, side in self.catches:
            left = when - t
            x, y = self.stand_at(when)
            if self.tall:
                y -= len(self.stand) / 2 + 3
            else:
                x += len(self.stand[0]) / 2
            if 0 < left < 1.7:
                along, across = left / 1.7 * reach, side * left * (14 if self.tall else 3 if self.ring else 6)
                wobble = math.sin(t * 9 + kind) * (1 if not self.tall else 2)
                x, y = (x + across + wobble, y - along) if self.tall else (x + along, y + across + wobble * 0.5)
                self.sprite(s, self.vegetables[kind], x, y)
            elif -0.4 < left <= 0:                                 # caught: sparks
                size = 2 if self.tall else 1
                for i in range(8):
                    r = -left * (45 if self.tall else 12)
                    a = i * math.pi / 4
                    s.rect(x + math.cos(a) * r, y + math.sin(a) * r, size, size, mix(CREAM, AMBER, -left * 2.5))

    def draw_spit(self, s, t):
        cx, cy, width, height = self.spit
        away = (1 - ease((t - SPIT + 0.6) / 1.2)) + ease((t - SERVE + 0.3) / 0.9)
        if away >= 1:
            return
        if self.tall:
            cy -= away * self.h * 0.7
        else:
            cx += away * 24
        sliced = ease((t - SPIT - 1) / 2.8)
        top, rows = round(cy - height / 2), round(height)
        s.rect(round(cx) - (1 if self.tall else 0), top - 3, 3 if self.tall else 1, rows + 6, COLORS["G"])
        grain = 4 if self.tall else 2
        for y in range(1, rows - 1):
            k = y / rows
            half = width / 2 * (1 - 0.45 * k) * (1 - 0.35 * sliced) * min(1, 0.6 + 3 * k)
            half += math.sin(y * 1.7) * (1.2 if self.tall else 0.4)
            x = round(cx - half)
            end = round(cx + half)
            while x < end:                                         # layers of meat, turning
                turn = math.asin(max(-1, min(1, (x - cx) / half)))
                piece = int((turn + t * 1.6) * 3.2 + (y // grain) * 1.7)
                color = MEAT[(piece * 7 + y // grain * 3) % 4]
                s.rect(x, top + y, min(grain // 2, end - x), 1, mix(color, (40, 14, 24), abs(x - cx) / half * 0.45))
                x += grain // 2
        if SPIT + 0.9 < t < SERVE - 0.3:                           # laser
            sx, sy = self.stand_at(t)
            sweep = math.sin((t - SPIT) * 4)
            on = mix(TEAL, WHITE, 0.5 + 0.5 * math.sin(t * 40))
            if self.tall:
                x, start = round(cx + sweep * width * 0.33), round(sy - len(self.stand) / 2)
                hit = round(cy + height * (0.30 - 0.12 * abs(sweep)))
                for y in range(hit, start):
                    k = (start - y) / max(1, start - hit)
                    s.rect(round(sx + (x - sx) * k) - 1, y, 2, 1, on)
                self.disc(s, x, hit, 3 + 2 * math.sin(t * 37), CREAM)
            else:
                start, hit = round(sx + len(self.stand[0]) / 2), round(cx - width * 0.28)
                goal = cy + sweep * height * 0.35
                for x in range(start, hit + 1):
                    k = (x - start) / max(1, hit - start)
                    s.rect(x, round(sy + (goal - sy) * k), 1, 1, on)
                s.rect(hit, round(goal) - 1, 1, 3, CREAM)
        for when, across, spin, kind in self.shavings:             # slices fly to the stand
            k = (t - when) / 0.9
            if 0 < k < 1:
                x1, y1 = (cx + across * width * 0.3, cy + height * 0.3) if self.tall else (cx - width * 0.3, cy + across * height * 0.4)
                x2, y2 = self.stand_at(t)
                bend = math.sin(math.pi * k) * spin * (22 if self.tall else 3)
                x, y = x1 + (x2 - x1) * k + (bend if self.tall else 0), y1 + (y2 - y1) * k + (0 if self.tall else bend)
                s.rect(x, y, 5 if self.tall else 2, 2 if self.tall else 1, mix(MEAT[kind], (255, 170, 90), 0.35))

    def draw_monster(self, s, t):
        if t < SERVE - 0.4:
            return
        cx, cy = self.monster_center(t)
        r = self.radius
        chew = EATEN < t < BURP - 0.35
        swell = 0.06 * ease((t - EATEN) / 0.3) * (1 - ease((t - BURP) / 0.4))
        r *= 1 + swell + (0.03 * math.sin(t * 20) if chew else 0)
        body, dark = (96, 66, 190), (68, 42, 146)
        for i in (-1, 0, 1):                                       # three eyes on stalks, but not on the ring
            if self.ring:
                break
            x, y = cx + i * r * 0.55, cy - r * (1.12 if i == 0 else 0.98)
            s.rect(round(x) - (1 if self.tall else 0), round(y), 3 if self.tall else 1, round(r * 0.45), dark)
        self.disc(s, cx, cy, r, dark)
        self.disc(s, cx - r * 0.06, cy - r * 0.06, r * 0.9, body)
        if not self.ring:
            for x, y, size in ((-0.62, 0.05, 0.13), (0.6, -0.2, 0.16), (0.48, 0.52, 0.1), (-0.4, 0.6, 0.12)):
                self.disc(s, cx + x * r, cy + y * r, size * r, TEAL)
        happy = t > BURP + 0.6
        blink = t % 2.3 < 0.12 or chew and int(t * 5) % 2
        for i in (-1, 0, 1):
            if self.ring:
                x, y = cx + i * 2, cy - 2
                s.rect(x, y, 1, 1, dark if blink else WHITE)
                continue
            x, y, size = cx + i * r * 0.55, cy - r * (1.12 if i == 0 else 0.98), r * 0.17
            if not self.tall:                                      # too small for circles
                x, y = round(x) - 1, max(0, round(y) - 1)
                s.rect(x, y, 3, 3, dark if blink else CREAM)
                if not blink:
                    s.rect(x + (1 + round(math.sin(t * 1.7)) if happy else 0), y + 1, 1, 1, COLORS["K"])
                continue
            self.disc(s, x, y, size, body if blink else CREAM)
            if not blink:
                look = math.sin(t * 1.7) * size * 0.3
                self.disc(s, x + (look if happy else -size * 0.25), y + size * 0.3, size * 0.5, COLORS["K"])
        # Mouth: opens for the food, chews, opens again for the burp, then smiles.
        if chew:
            opening = 0.1 + 0.08 * abs(math.sin(t * 14))
        elif t < EATEN:
            opening = 0.12 + 0.40 * ease((t - SERVE - 0.7) / 0.7)
        else:
            opening = 0.12 + 0.36 * ease((t - BURP + 0.3) / 0.25) * (1 - ease((t - BURP - 0.6) / 0.4))
        wide, my = r * (0.42 + 0.3 * opening), cy + r * 0.22
        if happy and not self.ring:
            for i in range(-round(wide), round(wide) + 1):
                s.rect(cx + i, my + r * 0.2 * (1 - (i / wide) ** 2), 1, 3 if self.tall else 1, COLORS["K"])
        else:
            self.disc(s, cx, my, wide, COLORS["K"], max(0.6 / wide, opening * r / wide))
            if self.tall and opening > 0.3:
                self.disc(s, cx, my + opening * r * 0.55, wide * 0.55, PINK, 0.35)
                for i in (-2, 0, 2):                               # teeth
                    s.rect(cx + i * 4 - 2, my - opening * r * 0.92, 4, 5, CREAM)

    def draw_sandwich(self, s, t):
        ready, throw = SERVE + 0.2, SERVE + 1.2
        if not ready < t < EATEN:
            return
        x, y = self.stand_at(t)
        if self.tall:
            y -= len(self.stand) / 2 + 10 * ease((t - ready) / 0.4)
        else:
            x += len(self.stand[0]) / 2 + 2
        k = max(0.0, (t - throw) / (EATEN - throw))
        mx, my = self.monster_center(t)
        my += self.radius * 0.22
        x, y = x + (mx - x) * k, y + (my - y) * k
        if self.tall:
            x += math.sin(math.pi * k) * self.w * 0.25
        elif not self.ring:
            y -= math.sin(math.pi * k) * 5
        self.sprite(s, self.sandwich, x, y, 0.4 * (1 - ease((t - ready) / 0.5)))

    def draw_logo(self, s, t):
        if t < BURP:
            return
        mx, my = self.monster_at
        my += self.radius * 0.22
        size = self.logo_scale
        for x, y, color, delay, swing in self.logo:
            k = (t - BURP - delay) / 1.0
            if k <= 0:
                continue
            k = ease(k)
            bend = math.sin(math.pi * k) * swing * (30 if self.tall else 3 if self.ring else 8)
            shine = max(0.0, 1 - abs((x + y) / size - (t - DONE) % 4 * 45 + 10) / 4) if t > DONE else 0
            if self.tall:
                shine = max(0.0, 1 - abs(x + y - self.logo_at[1] - (t - DONE) % 4 * 90 + 20) / 8) if t > DONE else 0
            hop = math.sin(t * 5 - x / size * 0.25) * (size if self.tall else 0.8) if t > DONE and not self.ring else 0
            s.rect(round(mx + (x - mx) * k + bend), round(my + (y - my) * k + bend * 0.5 + hop), size, size,
                   mix(mix(CREAM, color, k), WHITE, shine * 0.8))

    def draw(self, s, t):
        self.backdrop(s, t)
        if t < FLY + 1.2:
            self.title(s, t)
        self.draw_spit(s, t)
        self.draw_monster(s, t)
        if t > FLY - 0.4:
            self.flames(s, t)
            self.sprite(s, self.stand, *self.stand_at(t), 0.0)
        self.draw_vegetables(s, t)
        self.draw_sandwich(s, t)
        self.draw_logo(s, t)


STORIES = {}


def draw(surface, t):
    size = surface.w, surface.h
    if size not in STORIES:
        STORIES[size] = Story(*size)
    STORIES[size].draw(surface, t)
