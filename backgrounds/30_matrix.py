"""Matrix rain: one falling drop per column, each with its own speed, trail and gap."""
import random

MATRIX_SPEED = (3.0, 9.0)    # rows per second, min/max
MATRIX_TRAIL = (3, 8)        # trail length in rows, min/max
MATRIX_GAP = (2, 14)         # empty rows between drops in the same column, min/max
MATRIX_HEAD = (170, 255, 170)  # bright, nearly white leading pixel
MATRIX_TRAIL_COLOR = (0, 230, 60)
MATRIX_BASE = (0, 14, 4)     # faint glow behind the rain


def make_drops(rows, cols, seed=42):
    rnd = random.Random(seed)
    drops = []
    for _ in range(cols):
        trail = rnd.randint(*MATRIX_TRAIL)
        cycle = rows + trail + rnd.randint(*MATRIX_GAP)
        drops.append((rnd.uniform(*MATRIX_SPEED), rnd.uniform(0, cycle), trail, cycle))
    return drops


_drops = {}  # (rows, cols) -> drops, made once per display size


def drops_for(d):
    key = (d.rows, d.cols)
    if key not in _drops:
        _drops[key] = make_drops(*key)
    return _drops[key]


def render(d, t, levels, into):
    """Black/green 'digital rain': bright heads falling down each column with fading trails."""
    frame = [[None] * d.cols for _ in range(d.rows)]
    twinkle_step = int(t * 6)
    for x, (speed, phase, trail, cycle) in enumerate(drops_for(d)):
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
