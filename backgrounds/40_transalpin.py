"""Transalpin: a Swiss station sign, shown without the scrolling text."""
import math

from luxeria.gfx import mix, motion_trail

SHOW_TEXT = False  # the sign is shown without the scrolling text on top

# Red with an icon on the left and the name on blue.
# The icon is the left half of the SBB logo, turning into the CCC's Chaosknoten.
# It stands still for SIGN_HOLD seconds, then scrolls at the speed of the text.
SIGN_RED, SIGN_BLUE, SIGN_WHITE = (205, 0, 10), (8, 20, 125), (255, 255, 255)
SIGN_HOLD = 3.0
SIGN_NAME = [
    "###########.................................................###.............###...........",
    "###########.................................................###.............###...........",
    "###########.................................................###...........................",
    "....###.....###.##...#####...###.####....######.....#####...###..###.###....###..###.####.",
    "....###.....######..#######..#########..########...#######..###..########...###..#########",
    "....###.....####...##...###..####..###..###..###..##...###..###..####.####..###..####..###",
    "....###.....###........####..###...###..####..........####..###..###...###..###..###...###",
    "....###.....###......######..###...###...#####......######..###..###...###..###..###...###",
    "....###.....###.....###.###..###...###....#####....###.###..###..###...###..###..###...###",
    "....###.....###....###..###..###...###......####..###..###..###..###...###..###..###...###",
    "....###.....###....###..###..###...###..###..###..###..###..###..####.####..###..###...###",
    "....###.....###....########..###...###..########..########..###..########...###..###...###",
    "....###.....###.....####.###.###...###...######....####.###.###..###.###....###..###...###",
    ".................................................................###......................",
    ".................................................................###......................",
    ".................................................................###......................",
    ".................................................................###......................",
]
SIGN_ICON = [
    "......####..###.............",
    ".....####...###.............",
    "....####....###...#.#.......",
    "...####.....###....#.#.#....",
    "..####......###...###.##....",
    ".########################...",
    "######################.##...",
    ".####################.###...",
    "..####......###.....###.#...",
    "...####.....###......#.##...",
    "....####....###.......###...",
    ".....####...###.......#.##..",
    "......####..###......##..###",
    ".....................#.#.#..",
    "....................#..#.#..",
    "....................#.#..#..",
    "......................#.#...",
    "...................##.#.....",
    "......................#.....",
    ".......................#....",
]
# for displays with few rows
SIGN_NAME_SMALL = [
    "#####...........................#........#......",
    "..#.............................#...............",
    "..#....##..###..###...###..###..#..###...#..###.",
    "..#....#.....#..#..#.#.......#..#..#..#..#..#..#",
    "..#....#...###..#..#..##...###..#..#..#..#..#..#",
    "..#....#..#..#..#..#....#.#..#..#..#..#..#..#..#",
    "..#....#..####..#..#.###..####..#..###...#..#..#",
    "...................................#............",
    "...................................#............",
]
SIGN_ICON_SMALL = [
    "..##.#.......",
    ".##..#..#.#..",
    "##...#...##..",
    "###########..",
    "##...#...##..",
    ".##..#...#.#.",
    "..##.#..#..#.",
]


def station_sign(d):
    """The whole sign as rows of colors; on the ring exactly one lap long."""
    small = d.rows < len(SIGN_ICON)
    icon, name = (SIGN_ICON_SMALL, SIGN_NAME_SMALL) if small else (SIGN_ICON, SIGN_NAME)
    pad, gap = (2, 5) if small else (3, 8)  # around the icon, around the name
    red = len(icon[0]) + 2 * pad
    width = d.cols if d.ring else red + 2 * gap + len(name[0])
    sign = [[SIGN_RED] * red + [SIGN_BLUE] * (width - red) for _ in range(d.rows)]
    below = 2 if small else 4  # rows of the "p" below the baseline; the name is centered without them
    for shape, left, extra in ((icon, pad, 0), (name, red + gap, below)):
        top = min(d.rows - len(shape), (d.rows - len(shape) + extra) // 2)
        for y, line in enumerate(shape):
            for x, c in enumerate(line):
                if c == "#":
                    sign[top + y][left + x] = SIGN_WHITE
    return sign


def with_trail(sign, length, strength):
    """The sign with motion blur behind everything white."""
    trail = motion_trail([[color == SIGN_WHITE for color in column] for column in zip(*sign)], length, strength)
    blurred = [list(row) for row in sign]
    for x, y, opacity in trail:
        x %= len(sign[0])  # the sign repeats
        if sign[y][x] != SIGN_WHITE:
            blurred[y][x] = tuple(int(c) for c in mix(sign[y][x], SIGN_WHITE, opacity))
    return blurred


_signs = {}  # (rows, cols, ring) -> the sign with each length of motion blur, made once per display


def signs_for(d):
    key = (d.rows, d.cols, d.ring)
    if key not in _signs:
        sign = station_sign(d)
        _signs[key] = [with_trail(sign, length, d.blur_strength) for length in range(d.blur_length + 1)]
    return _signs[key]


def render(d, t, levels, into):
    """Swiss station sign for "Transalpin", without the scrolling text on top."""
    # Position from the frame number, like the text, so it moves in even steps.
    signs = signs_for(d)
    width = len(signs[0][0])
    frame = max(0, round((into - SIGN_HOLD) * d.fps))
    shift = math.floor(frame * abs(d.scroll_speed) * d.text_scale / d.fps)
    sign = signs[d.trail_length(shift, width, 2)]  # the first lap is sharp, the second one blurred
    return [[row[(x + shift) % width] for x in range(d.cols)] for row in sign]
