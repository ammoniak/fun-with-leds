"""Blinkenlights: windows of a building used as big pixels, showing one pattern after another."""
import math

from luxeria.gfx import mix, scatter, text_light

WINDOW_PATTERN_SECONDS = 7.5
WINDOW_LIT = (255, 165, 50)
WINDOW_BLUISH = (190, 205, 255)  # a few windows, while no picture is shown
WINDOW_DARK = (14, 18, 46)
WINDOW_WALL = (26, 16, 20)
HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]
HEART_SMALL = ["#.#", "###", ".#."]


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


def render(d, t, levels, into):
    """A building at night whose windows are big pixels, after the CCC's Blinkenlights (2001)."""
    cell_w, cell_h = (5, 3) if d.ring else (4, 4)  # one window with the wall right of and below it
    w, h = d.cols // cell_w, d.rows // cell_h
    pos = into / WINDOW_PATTERN_SECONDS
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
