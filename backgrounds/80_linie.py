"""Linie: a one-line cartoon about a rocket that will not start, shown without the scrolling text.

A white line on a flat background is the ground, a little figure that grows out of it and a
plunger. On it stands the rocket from the Fairydust launch. The figure tries twice to launch
it, walks over and kicks it, stomps off - and then the rocket takes off after all and pulls
the line, with the figure on it, out of the picture. The story takes STORY_SECONDS; for the
rest of the time the line comes back and the figure wonders where the rocket went.
"""
import random

SHOW_TEXT = False  # the figure needs the room

STORY_START = 1.0      # seconds after the background starts, so the crossfade does not hide the beginning
STORY_SECONDS = 20.0   # the tries, the kicks, the liftoff and the empty sky

WHITE, YELLOW, SMOKE = (255, 255, 255), (255, 220, 40), (170, 170, 180)
FLAME = [(255, 250, 200), (255, 170, 30), (230, 50, 0)]  # nozzle to tip
GLITTER = [(255, 60, 170), (60, 220, 255), (255, 210, 60), (190, 110, 255)]
# The background shows the figure's mood: (second of the story, color), blended in between.
CALM, UNEASY, ANNOYED, RAGE, SULK, NIGHT = (0, 70, 120), (60, 70, 110), (170, 90, 0), (110, 0, 20), (50, 40, 110), (5, 5, 30)
MOOD = [(0, CALM), (5.2, CALM), (6, UNEASY), (8.4, UNEASY), (9.2, ANNOYED), (10.3, ANNOYED), (10.6, RAGE),
        (12.6, RAGE), (13.6, SULK), (15, SULK), (17.5, NIGHT), (20, NIGHT), (21.5, CALM)]

# The rocket of the Fairydust launch; the small one is for displays with few rows.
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
ROCKET_SMALL = ["..W..",
                ".WWG.",
                ".WBG.",
                ".WWG.",
                "RWWGR",
                "R.D.R"]

SYMBOLS = {"?": ["###", "..#", ".#.", "...", ".#."],
           "!": [".#.", ".#.", ".#.", "...", ".#."]}

# Columns: where the figure appears, where it stops after stomping off, the plunger, the rocket.
START_X, AWAY_X, PLUNGER_X, ROCKET_X = 6, 8, 22, 37


class Layout:
    """Sizes and positions for one display."""

    def __init__(self, d):
        self.rows, self.cols, self.ring = d.rows, d.cols, d.ring
        self.small = d.rows < 20
        self.base = d.rows - (2 if self.small else 4)  # row of the ground line
        self.height = 5 if self.small else 8           # of the figure
        self.half = 1 if self.small else 2             # half its width
        self.rocket = ROCKET_SMALL if self.small else ROCKET
        self.fin = len(self.rocket[0]) // 2            # columns from the middle of the rocket to its fins
        self.foot_l, self.foot_r = ROCKET_X - self.fin, ROCKET_X + self.fin
        self.stand_x = PLUNGER_X - self.half - 3       # where the figure presses the plunger
        self.kick_x = self.foot_l - self.half - 3      # where it kicks the rocket
        # arm from the shoulder: (columns forward, rows down)
        self.arm_rest, self.arm_up, self.arm_press = ((1, 1), (1, -2), (3, 0)) if self.small else ((1, 1), (2, -4), (3, 1))
        rnd = random.Random(5)
        self.stars = [(rnd.randrange(d.cols), rnd.randrange(self.base)) for _ in range(d.rows * d.cols // 90)]


def mix(a, b, k):
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


def mood_color(s):
    for (s0, c0), (s1, c1) in zip(MOOD, MOOD[1:]):
        if s < s1:
            return mix(c0, c1, max(0.0, (s - s0) / (s1 - s0)))
    return MOOD[-1][1]


def jitter(s, rate=16):
    """-1, 0, 1, 0, ... for things that shake."""
    return (-1, 0, 1, 0)[int(s * rate) % 4]


def scene(s, lay):
    """Everything that changes over time, for second s of the story."""
    full = lay.height
    v = dict(reveal=lay.cols, figure=True, x=lay.stand_x, height=full, face=1, arm=lay.arm_rest, mouth=False,
             kick=False, plunger=2, rocket=True, rocket_dx=0, hop=0, rise=0.0, ends=0.0, flame=0.0, smoke=0.0,
             symbol=None, scribble=False, shake=0, stars=0.0)

    def walk(x0, x1, start, seconds):
        k = min(1.0, (s - start) / seconds)
        return dict(x=round(x0 + (x1 - x0) * k), height=full - int(s * 6) % 2 if k < 1 else full)

    if s < 1.5:                       # the line is drawn in from the left
        v.update(reveal=lay.cols * s / 1.5, figure=False)
    elif s < 2.0:                     # the figure grows out of the line
        v.update(x=START_X, height=round(full * (s - 1.5) / 0.5))
    elif s < 3.5:                     # and walks over to the plunger
        v.update(walk(START_X, lay.stand_x, 2.0, 1.5))
    elif s < 6.5:                     # first try: a press, some rattling, a puff
        if s < 4.0:
            v.update(arm=lay.arm_up)
        elif s < 4.4:
            v.update(arm=lay.arm_press, plunger=1)
        if 4.0 <= s < 5.2:
            v.update(rocket_dx=jitter(s), flame=0.15)
        if 5.2 <= s < 5.9:
            v.update(smoke=1 - (s - 5.2) / 0.7)
        if s >= 5.5:
            v.update(symbol="?")
    elif s < 9.0:                     # second try: pumping the plunger, a short hop, nothing
        if s < 7.7 and (s * 2) % 1 < 0.5:
            v.update(arm=lay.arm_press, plunger=1)
        if 6.7 <= s < 8.4:
            v.update(rocket_dx=jitter(s, 24))
        if 7.7 <= s < 8.4:
            v.update(flame=0.5, arm=lay.arm_up, mouth=True, hop=1 if 7.9 <= s < 8.3 else 0)
        if 8.4 <= s < 9.0:
            v.update(smoke=1 - (s - 8.4) / 0.6)
        if s >= 8.6:
            v.update(symbol="!")
    elif s < 10.5:                    # enough: it marches over to the rocket, trampling the plunger flat
        v.update(walk(lay.stand_x, lay.kick_x, 9.0, 1.4), mouth=True)
        if v["x"] + lay.half >= PLUNGER_X - 1:
            v.update(plunger=0)
    elif s < 12.6:                    # three kicks against the rocket
        strike = (s - 10.5) % 0.7 >= 0.4
        v.update(x=lay.kick_x - (0 if strike else 1), kick=strike, rocket_dx=1 if strike else 0,
                 arm=lay.arm_up if strike else lay.arm_rest, mouth=True, scribble=True, plunger=0)
    elif s < 15.0:                    # it stomps off; behind its back the rocket comes to life
        v.update(walk(lay.kick_x, AWAY_X, 12.6, 1.9), face=-1, scribble=s < 14.0, plunger=0)
        if s >= 13.6:
            k = (s - 13.6) / 1.4
            v.update(rocket_dx=jitter(s, 24), flame=0.15 + 0.5 * k, smoke=0.6 * k)
        if s >= 14.6:                 # it turns around
            v.update(face=1, symbol="!", mouth=True)
    elif s < 18.4:                    # liftoff: the rocket pulls the line and the figure along
        u = s - 15.0
        v.update(x=AWAY_X, rise=4 * u * u, ends=8 * max(0.0, u - 1.4) ** 2, flame=1.0, smoke=max(0.0, 1 - u),
                 rocket_dx=jitter(s, 24), arm=lay.arm_up if int(s * 8) % 2 else lay.arm_rest, mouth=True,
                 shake=jitter(s, 12) if u < 1.5 else 0, plunger=0, stars=min(1.0, max(0.0, (u - 1.0) / 1.5)))
    elif s < STORY_SECONDS:           # empty night sky
        v.update(figure=False, rocket=False, reveal=0, stars=1.0)
    else:                             # after the story: a new line, and the figure looks for its rocket
        e = s - STORY_SECONDS
        v.update(rocket=False, figure=e >= 1.5, reveal=lay.cols * min(1.0, e / 1.5), stars=max(0.0, 1 - e / 1.5))
        if e < 2.0:
            v.update(x=START_X, height=round(full * (e - 1.5) / 0.5))
        elif e < 3.5:
            v.update(walk(START_X, lay.stand_x, STORY_SECONDS + 2.0, 1.5))
        else:
            v.update(symbol="?", arm=lay.arm_up if (e - 3.5) % 2.4 >= 1.6 else lay.arm_rest)
    return v


def draw_line(put, x0, y0, x1, y1):
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        put(x0, y0)
        if (x0, y0) == (x1, y1):
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


_layouts = {}  # (rows, cols, ring) -> Layout, made once per display


def render(d, t, levels, into):
    key = (d.rows, d.cols, d.ring)
    if key not in _layouts:
        _layouts[key] = Layout(d)
    lay = _layouts[key]
    rows, cols = lay.rows, lay.cols
    s = max(0.0, into - STORY_START)
    v = scene(s, lay)
    bg = mood_color(s)
    if v["scribble"] and int(s * 8) % 2:
        bg = mix(bg, (255, 90, 40), 0.35)  # the red flickers while it swears
    grid = [[bg] * cols for _ in range(rows)]
    rng = random.Random(int(t * 12))
    shake = v["shake"]

    def put(x, y, color, limit=cols):
        if x >= limit:
            return
        x += shake
        if lay.ring:
            x %= cols
        if 0 <= x < cols and 0 <= y < rows:
            grid[y][x] = color

    def white(x, y):
        put(x, y, WHITE, v["reveal"])

    rise, ends = v["rise"], v["ends"]

    def ground(x):
        """Row of the line at column x; during liftoff it runs straight from the rocket to both ends."""
        if x < lay.foot_l:
            dist, reach = lay.foot_l - x, lay.foot_l
        else:
            dist, reach = max(0, x - lay.foot_r), cols - 1 - lay.foot_r
        if lay.ring:  # the line is a loop: its far end is opposite the rocket
            around = cols - len(lay.rocket[0])
            dist, reach = min(dist, around - dist), around / 2
        return round(lay.base - (rise + (ends - rise) * dist / reach))

    for x, y in lay.stars:
        if v["stars"] > 0:
            put(x - shake, y, mix(bg, WHITE, v["stars"] * rng.choice((0.5, 0.8, 1.0))))

    spread = 2 * lay.fin + 1
    for _ in range(int(v["smoke"] * 16)):
        put(ROCKET_X + rng.randint(-spread, spread), lay.base - 1 - rng.randint(0, 3), mix(bg, SMOKE, rng.choice((0.4, 0.7, 1.0))))

    # The line, with gaps where the figure and the plunger stand on it.
    x, height, face, half = v["x"], v["height"], v["face"], lay.half
    figure = v["figure"] and height >= 2
    plunger = v["plunger"]
    gaps = set(range(x - half + 1, x + half)) if figure else set()
    if plunger:
        gaps.add(PLUNGER_X)
    for column in range(cols - 1):
        if column not in gaps and column + 1 not in gaps:
            draw_line(white, column, ground(column), column + 1, ground(column + 1))
    if lay.ring:
        draw_line(white, cols - 1, ground(cols - 1), cols, ground(0))
    if plunger:
        left, right = ground(PLUNGER_X - 1), ground(PLUNGER_X + 1)
        draw_line(white, PLUNGER_X - 1, left, PLUNGER_X - 1, left - plunger)
        draw_line(white, PLUNGER_X - 1, left - plunger, PLUNGER_X + 1, right - plunger)
        draw_line(white, PLUNGER_X + 1, right - plunger, PLUNGER_X + 1, right)

    if v["rocket"]:
        rx, bottom = ROCKET_X + v["rocket_dx"], ground(ROCKET_X) - v["hop"]
        if v["flame"] > 0 and rise < 2:   # still on the ground: flicker at the nozzle, sparks to the sides
            for _ in range(int(v["flame"] * 8)):
                put(ROCKET_X + rng.choice((-1, 1)) * (lay.fin + rng.randint(1, 4)), lay.base - rng.randint(1, 2), rng.choice(FLAME[1:]))
        elif v["flame"] > 0:              # flying: a long flame, and glitter like Fairydust
            length = (3 if lay.small else 7) + rng.randint(0, 3)
            for i in range(length):
                wide = 1 if i < length * 0.6 and not lay.small else 0
                for fx in range(rx - wide, rx + wide + 1):
                    put(fx + rng.choice((0, 0, 0, -1, 1)), bottom + 1 + i, FLAME[min(2, i * 3 // length)])
            for _ in range(10):
                put(rx + rng.randint(-lay.fin, lay.fin), bottom + length + rng.randint(0, 9), rng.choice(GLITTER))
        top = bottom - len(lay.rocket)
        for y, line in enumerate(lay.rocket):
            for i, c in enumerate(line):
                if c != ".":
                    put(rx - lay.fin + i, top + y, ROCKET_COLORS[c], v["reveal"])
        if v["flame"] > 0 and rise < 2 and rng.random() < v["flame"] * 1.6:
            put(rx + rng.randint(-1, 1) * (not lay.small), bottom - 1, rng.choice(FLAME))

    if figure:
        left, right = ground(x - half), ground(x + half)
        top = min(left, right) - height
        points = [(x - half, left), (x - half, top + 1), (x - half + 1, top), (x + half - 1, top), (x + half, top + 1), (x + half, right)]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            draw_line(white, x0, y0, x1, y1)
        if height >= 4:
            shoulder = top + min(3 if lay.small else 6, height - 2)
            ax, ay = v["arm"]
            draw_line(white, x + half * face, shoulder, x + (half + ax) * face, shoulder + ay)
            white(x + (half + 1) * face, top + (2 if lay.small else 3))  # nose
            if not lay.small:
                white(x, top + 2)  # eye
                if v["mouth"]:
                    put(x + half * face, top + 5, bg)  # a gap in the outline: shouting
            if v["kick"]:
                foot = min(left, right)
                draw_line(white, x + half, foot - 1, x + half + 2, foot - 2)
                for _ in range(4):
                    put(lay.foot_l + rng.randint(-2, 0), foot - rng.randint(1, 5), YELLOW)
        if v["scribble"]:
            for _ in range(7):
                put(x + rng.randint(-4, 4), max(0, top - rng.randint(2, 6)) if not lay.small else rng.randint(0, 1),
                    rng.choice((YELLOW, (0, 0, 0), WHITE)))
        elif v["symbol"]:
            # above the head, or behind the figure where there is no room above
            sx, sy = (x - face * 5 - 1, max(0, top - 1)) if lay.small else (x - 1, top - 7)
            for r, row in enumerate(SYMBOLS[v["symbol"]]):
                for c, mark in enumerate(row):
                    if mark == "#":
                        put(sx + c, sy + r, YELLOW)
    return grid
