"""SBB CFF FFS: bold mirror-symmetric Swiss Federal Railways logo (<+>) on SBB Red."""
import math

SHOW_TEXT = False

SBB_RED = (225, 0, 0)
SBB_WHITE = (255, 255, 255)

# Compact 7x15 SBB emblem for the 9-row round ring display
RING_EMBLEM = [
    "....###.#.###..",
    "...###..#..###.",
    "..###...#...###",
    ".#############.",
    "..###...#...###",
    "...###..#..###.",
    "....###.#.###..",
]


def _build_square(rows, cols):
    frame = [[SBB_RED] * cols for _ in range(rows)]
    ox = (cols - 48) // 2
    oy = (rows - 24) // 2

    def set_w(x, y):
        px, py = x + ox, y + oy
        if 0 <= px < cols and 0 <= py < rows:
            frame[py][px] = SBB_WHITE

    # Center vertical bar of the Swiss cross (x=22..25, y=2..21)
    for y in range(2, 22):
        for x in range(22, 26):
            set_w(x, y)

    # Horizontal bar stopping cleanly inside the pointed chevron tips
    x_tip = 4
    for y in range(10, 14):
        for x in range(x_tip + 2, 47 - x_tip - 1):
            set_w(x, y)

    # Symmetric 45-degree hollow chevrons (< and >)
    for dy in range(10):
        y_up = 11 - dy
        y_dn = 12 + dy
        x_start = x_tip + dy
        for dx in range(5):
            xl = x_start + dx
            xr = 47 - xl
            set_w(xl, y_up)
            set_w(xl, y_dn)
            set_w(xr, y_up)
            set_w(xr, y_dn)

    return frame


def _build_ring(rows, cols):
    frame = [[SBB_RED] * cols for _ in range(rows)]
    top = max(0, (rows - len(RING_EMBLEM)) // 2)
    step = cols // 5  # 5 evenly spaced SBB logos around the 110-col ring
    for i in range(5):
        base_x = i * step + (step - len(RING_EMBLEM[0])) // 2
        for gy, line in enumerate(RING_EMBLEM):
            for gx, c in enumerate(line):
                if c == "#":
                    frame[top + gy][(base_x + gx) % cols] = SBB_WHITE
    return frame


_cache = {}


def render(d, t, levels, into):
    """Bold SBB logo filling the 2:1 square matrix; scrolling emblems around the round ring."""
    key = (d.rows, d.cols, d.ring)
    if key not in _cache:
        if d.ring or d.rows < 20 or d.cols < 44:
            _cache[key] = _build_ring(d.rows, d.cols)
        else:
            _cache[key] = _build_square(d.rows, d.cols)

    base = _cache[key]
    if d.ring:
        # Smooth steady scroll (12 px/s divides 24 fps cleanly: 1 step every 2 frames)
        shift = math.floor(round(into * d.fps) * 12 / d.fps) % d.cols
        return [[row[(x + shift) % d.cols] for x in range(d.cols)] for row in base]
    return base
