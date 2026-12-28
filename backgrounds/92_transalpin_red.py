"""40C3 Transalpin Red Emblem: the red SBB-arrow + Chaosknoten icon on SBB Red."""
import math

SHOW_TEXT = False

SBB_RED = (225, 0, 0)
SBB_WHITE = (255, 255, 255)
SBB_EDGE = (242, 115, 115)  # subtle anti-aliasing for diagonal knot curves

# Official 40C3 Transalpin red-square icon (26x22):
# SBB left-arrow intertwined with the CCC Chaosknoten & hanging tails.
# '#' = pure white, ':' = soft anti-aliased edge, '.' = SBB red background.
ICON_SQUARE = [
    ".....:####................",
    "....:####.................",
    "...:####....##:#..........",
    "..:###:....##:##:.........",
    "..####::::##:##:##........",
    ".:#######:.##:##:##.......",
    "###########::##:##:.......",
    ".###########:##:##:#......",
    "..####:....###:##::#......",
    "...:###:.....##:##.#......",
    "....:###.......##.###.....",
    ".....####.....##.##.##..:#",
    "......####.....::##.####:.",
    "..................##.:#...",
    ".................:#:#.#...",
    ".................##.#.#...",
    ".................#:.#.#...",
    ".................#:.###...",
    "...................#:#:...",
    ".................:#::#....",
    ".................#.##.#:..",
    ".................:#..###..",
]

# Compact 7x14 icon for the 9-row round ring display
ICON_RING = [
    "..##.#........",
    ".##..#..#.#...",
    "##...#...##...",
    "###########...",
    "##...#...##...",
    ".##..#...#.#..",
    "..##.#..#..#..",
]


def _build_square(rows, cols):
    frame = [[SBB_RED] * cols for _ in range(rows)]
    h, w = len(ICON_SQUARE), len(ICON_SQUARE[0])
    ox = (cols - w) // 2
    oy = (rows - h) // 2
    for gy, line in enumerate(ICON_SQUARE):
        py = oy + gy
        if not (0 <= py < rows):
            continue
        for gx, c in enumerate(line):
            px = ox + gx
            if 0 <= px < cols:
                if c == "#":
                    frame[py][px] = SBB_WHITE
                elif c == ":":
                    frame[py][px] = SBB_EDGE
    return frame


def _build_ring(rows, cols):
    frame = [[SBB_RED] * cols for _ in range(rows)]
    top = max(0, (rows - len(ICON_RING)) // 2)
    step = cols // 5  # 5 evenly spaced emblems around the 110-col ring
    for i in range(5):
        base_x = i * step + (step - len(ICON_RING[0])) // 2
        for gy, line in enumerate(ICON_RING):
            for gx, c in enumerate(line):
                if c == "#":
                    frame[top + gy][(base_x + gx) % cols] = SBB_WHITE
    return frame


_cache = {}


def render(d, t, levels, into):
    """Big 40C3 Transalpin red-part emblem on 24x48; scrolling emblems around the 9x110 ring."""
    key = (d.rows, d.cols, d.ring)
    if key not in _cache:
        if d.ring or d.rows < 22 or d.cols < 26:
            _cache[key] = _build_ring(d.rows, d.cols)
        else:
            _cache[key] = _build_square(d.rows, d.cols)

    base = _cache[key]
    if d.ring:
        shift = math.floor(round(into * d.fps) * 12 / d.fps) % d.cols
        return [[row[(x + shift) % d.cols] for x in range(d.cols)] for row in base]
    return base
