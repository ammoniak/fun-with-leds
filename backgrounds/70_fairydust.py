"""Fairydust launch: the CCC's rocket lifting off, trailing glitter."""
import math

from luxeria.gfx import mix, scatter, text_light

# Times in seconds after the background starts (`into`).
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


def render(d, t, levels, into):
    """The CCC's rocket Fairydust lifting off, trailing glitter; on the ring it flies laps instead."""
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
