"""40C3 <-> Transalpin: smooth 2D SDF liquid morph between the 40C3 logo and Transalpin station sign."""
import math

from luxeria.gfx import mix

SHOW_TEXT = False

# Official 40C3 "Model Citizens" palette
BG_40C3 = (2, 10, 2)
NEUTRAL = (223, 238, 213)
GREEN = (117, 215, 75)
TEAL = (19, 210, 195)
PERIWINKLE = (153, 159, 205)
LAVENDER = (183, 143, 191)
HOT_PINK = (245, 85, 158)
ORANGE = (245, 135, 45)
AMBER = (255, 190, 55)

# Official 40C3 Transalpin Bahnhofsschild palette
TRANS_RED = (225, 0, 0)
TRANS_BLUE = (22, 42, 132)
TRANS_WHITE = (255, 255, 255)
TRANS_EDGE_RED = (200, 15, 15)

GLYPHS_40C3 = {
    "4": [
        ".....####", "....#####", "...######", "..###.###",
        ".###..###", "###...###", "###...###", "###...###",
        "#########", "#########", "#########", "......###",
        "......###", "......###", "......###", "......###",
    ],
    "0": [
        ".#######.", "#########", "#########", "###...###",
        "###...###", "###...###", "###...###", "###...###",
        "###...###", "###...###", "###...###", "###...###",
        "###...###", "#########", "#########", ".#######.",
    ],
    "C": [
        ".#######.", "#########", "#########", "###...###",
        "###...###", "###......", "###......", "###......",
        "###......", "###......", "###......", "###...###",
        "###...###", "#########", "#########", ".#######.",
    ],
    "3": [
        ".#######.", "#########", "#########", "###...###",
        "......###", "......###", "...#####.", "...#####.",
        "...#####.", "......###", "......###", "......###",
        "###...###", "#########", "#########", ".#######.",
    ],
}

FONT_TRANSALPIN = {
    "T": ["###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "...", "..."],
    "r": ["...", "...", "...", "##", "#.", "#.", "#.", "#.", "..", ".."],
    "a": ["...", "...", "...", "##.", "..#", "###", "#.#", "###", "...", "..."],
    "n": ["...", "...", "...", "##.", "#.#", "#.#", "#.#", "#.#", "...", "..."],
    "s": ["...", "...", "...", ".##", "#..", ".#.", "..#", "##.", "...", "..."],
    "l": ["#", "#", "#", "#", "#", "#", "#", "#", ".", "."],
    "p": ["...", "...", "...", "##.", "#.#", "#.#", "#.#", "##.", "#..", "#.."],
    "i": [".", "#", ".", "#", "#", "#", "#", "#", ".", "."],
}

CHAOS_ARROW = [
    "....##.....",
    "...##..#...",
    "..##..###..",
    ".##..#..##.",
    "######.###.",
    ".##...####.",
    "..##..###..",
    "...##..##..",
    "....##..#..",
    ".......###.",
    "......#.#.#",
    "......#..#.",
    ".......##..",
    "......#..#.",
]

# Compact 7-row glyphs for the 9-row round ring display
RING_40C3 = {
    "4": ["...##", "..###", ".#.##", "#####", "...##", "...##", "...##"],
    "0": [".###.", "##.##", "##.##", "##.##", "##.##", "##.##", ".###."],
    "C": [".###.", "##.##", "##...", "##...", "##...", "##.##", ".###."],
    "3": [".###.", "##.##", "...##", "..##.", "...##", "##.##", ".###."],
}
RING_TRANS_NAME = [
    "#####...........................#........#......",
    "..#.............................#...............",
    "..#....##..###..###...###..###..#..###...#..###.",
    "..#....#.....#..#..#.#.......#..#..#..#..#..#..#",
    "..#....#...###..#..#..##...###..#..#..#..#..#..#",
    "..#....#..#..#..#..#....#.#..#..#..#..#..#..#..#",
    "..#....#..####..#..#.###..####..#..###...#..#..#",
]
RING_TRANS_ICON = [
    "..##.#.......",
    ".##..#..#.#..",
    "##...#...##..",
    "###########..",
    "##...#...##..",
    ".##..#...#.#.",
    "..##.#..#..#.",
]

MORPH_SECONDS = 3.0
HOLD_40C3 = 5.0
HOLD_TRANS = 6.0


def _dim(col, f):
    return (int(col[0] * f), int(col[1] * f), int(col[2] * f))


def _smoothstep(t):
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return t * t * (3.0 - 2.0 * t)


def _smootherstep(t):
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def _lerp_col(c1, c2, t):
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _compute_sdf(mask, rows, cols):
    inside = [(x, y) for y in range(rows) for x in range(cols) if mask[y][x]]
    outside = [(x, y) for y in range(rows) for x in range(cols) if not mask[y][x]]
    sdf = [[0.0] * cols for _ in range(rows)]
    for y in range(rows):
        for x in range(cols):
            if mask[y][x]:
                md2 = min((x - ox) * (x - ox) + (y - oy) * (y - oy) for ox, oy in outside)
                sdf[y][x] = max(-1.5, -(math.sqrt(md2) - 0.5))
            else:
                md2 = min((x - ix) * (x - ix) + (y - iy) * (y - iy) for ix, iy in inside)
                sdf[y][x] = min(5.0, math.sqrt(md2) - 0.5)
    return sdf


def _build_square_layers(rows, cols):
    bg_a = [[BG_40C3] * cols for _ in range(rows)]
    mask_a = [[False] * cols for _ in range(rows)]
    col_a = [[GREEN] * cols for _ in range(rows)]

    # 40C3 border & palette bars (centered on 48x24)
    ox = (cols - 48) // 2
    oy = (rows - 24) // 2

    def set_bg_a(x, y, c):
        px, py = x + ox, y + oy
        if 0 <= px < cols and 0 <= py < rows:
            bg_a[py][px] = c

    for x in (0, 1, 2, 45, 46, 47):
        set_bg_a(x, 0, NEUTRAL)
        set_bg_a(x, 23, NEUTRAL)
    for y in (0, 1, 2, 21, 22, 23):
        set_bg_a(0, y, NEUTRAL)
        set_bg_a(47, y, NEUTRAL)

    palette_bars = [GREEN, TEAL, PERIWINKLE, LAVENDER, HOT_PINK, ORANGE, AMBER]
    bar_x = 4
    for col in palette_bars:
        for dx in range(4):
            set_bg_a(bar_x + dx, 0, col)
            set_bg_a(47 - (bar_x + dx), 23, col)
        bar_x += 6
    for y in (6, 7, 11, 12, 16, 17):
        set_bg_a(0, y, _dim(GREEN, 0.55))
        set_bg_a(47, y, _dim(HOT_PINK, 0.55))

    for y in range(rows):
        for x in range(cols):
            lx = x - ox
            if lx < 13:
                col_a[y][x] = GREEN
            elif lx < 24:
                col_a[y][x] = TEAL
            elif lx < 35:
                col_a[y][x] = HOT_PINK
            else:
                col_a[y][x] = AMBER

    chars = [
        ("4", 3, GREEN, _dim(TEAL, 0.35)),
        ("0", 14, TEAL, _dim(PERIWINKLE, 0.35)),
        ("C", 25, HOT_PINK, _dim(LAVENDER, 0.35)),
        ("3", 36, AMBER, _dim(ORANGE, 0.35)),
    ]
    for ch, x_off, col, sh in chars:
        for gy, line in enumerate(GLYPHS_40C3[ch]):
            for gx, c in enumerate(line):
                if c == "#":
                    set_bg_a(x_off + gx + 1, 4 + gy + 1, sh)
                    px, py = x_off + gx + ox, 4 + gy + oy
                    if 0 <= px < cols and 0 <= py < rows:
                        mask_a[py][px] = True
                        col_a[py][px] = col

    # Transalpin Bahnhofsschild layer
    bg_b = [[TRANS_BLUE] * cols for _ in range(rows)]
    mask_b = [[False] * cols for _ in range(rows)]
    for y in range(rows):
        ly = y - oy
        for x in range(cols):
            lx = x - ox
            if ly >= 22:
                bg_b[y][x] = TRANS_WHITE
            elif lx < 11:
                bg_b[y][x] = TRANS_RED
            elif lx == 11:
                bg_b[y][x] = TRANS_WHITE
            else:
                bg_b[y][x] = TRANS_BLUE

    for gy, line in enumerate(CHAOS_ARROW):
        for gx, c in enumerate(line):
            if c == "#":
                px, py = gx + ox, 8 + gy + oy
                if 0 <= px < cols and 0 <= py < rows:
                    mask_b[py][px] = True

    for lx, ly in ((6, 22), (8, 22), (7, 23), (9, 23)):
        px, py = lx + ox, ly + oy
        if 0 <= px < cols and 0 <= py < rows:
            bg_b[py][px] = TRANS_EDGE_RED

    cur_x = 13
    for ch in "Transalpin":
        glyph = FONT_TRANSALPIN[ch]
        w = len(glyph[0])
        for gy, line in enumerate(glyph):
            for gx, c in enumerate(line):
                if c == "#":
                    px, py = cur_x + gx + ox, 9 + gy + oy
                    if 0 <= px < cols and 0 <= py < rows:
                        mask_b[py][px] = True
        cur_x += w if ch == "T" else w + 1

    return bg_a, mask_a, col_a, bg_b, mask_b


def _build_ring_frames(rows, cols):
    """Build static 40C3 and Transalpin frames for the 9x110 ring display."""
    f_40c3 = [[BG_40C3] * cols for _ in range(rows)]
    palette = [GREEN, TEAL, PERIWINKLE, LAVENDER, HOT_PINK, ORANGE, AMBER]
    for x in range(cols):
        if (x // 4) % 2 == 0:
            c = palette[(x // 8) % len(palette)]
            f_40c3[0][x] = c
            f_40c3[rows - 1][cols - 1 - x] = c

    # Repeat "40C3" twice evenly around the 110-col ring
    ring_chars = [("4", GREEN), ("0", TEAL), ("C", HOT_PINK), ("3", AMBER)]
    block_w = 5 * 4 + 3 * 2  # 26 cols
    top = max(0, (rows - 7) // 2)
    for start in (14, 14 + cols // 2):
        cx = start
        for ch, col in ring_chars:
            for gy, line in enumerate(RING_40C3[ch]):
                for gx, c in enumerate(line):
                    if c == "#":
                        f_40c3[top + gy][(cx + gx) % cols] = col
            cx += 7

    # Ring Transalpin station sign
    red_w = len(RING_TRANS_ICON[0]) + 4
    f_trans = [[TRANS_RED if x < red_w else (TRANS_WHITE if x == red_w else TRANS_BLUE)
                for x in range(cols)] for _ in range(rows)]
    for gy, line in enumerate(RING_TRANS_ICON):
        for gx, c in enumerate(line):
            if c == "#":
                f_trans[top + gy][2 + gx] = TRANS_WHITE
    name_x = red_w + 5
    for gy, line in enumerate(RING_TRANS_NAME):
        for gx, c in enumerate(line):
            if c == "#":
                f_trans[top + gy][(name_x + gx) % cols] = TRANS_WHITE

    return f_40c3, f_trans


def _prebake_square(rows, cols, fps):
    bg_a, mask_a, col_a, bg_b, mask_b = _build_square_layers(rows, cols)
    sdf_a = _compute_sdf(mask_a, rows, cols)
    sdf_b = _compute_sdf(mask_b, rows, cols)
    steps = max(2, int(round(MORPH_SECONDS * fps)))
    frames = []
    for i in range(steps + 1):
        t = i / float(steps)
        frame = []
        for y in range(rows):
            row = []
            for x in range(cols):
                if t <= 0.0:
                    row.append(col_a[y][x] if mask_a[y][x] else bg_a[y][x])
                elif t >= 1.0:
                    row.append(TRANS_WHITE if mask_b[y][x] else bg_b[y][x])
                else:
                    u = _smootherstep(t * 1.28 - (x / float(cols)) * 0.28)
                    br, bg_, bb = _lerp_col(bg_a[y][x], bg_b[y][x], u)
                    d = sdf_a[y][x] * (1.0 - u) + sdf_b[y][x] * u
                    soft = 0.55 + 0.45 * math.sin(u * math.pi)
                    alpha = 0.5 - (d / soft)
                    if alpha <= 0.0:
                        row.append((br, bg_, bb))
                    elif alpha >= 1.0:
                        row.append(_lerp_col(col_a[y][x], TRANS_WHITE, u))
                    else:
                        a = _smoothstep(alpha)
                        fr, fg_, fb = _lerp_col(col_a[y][x], TRANS_WHITE, u)
                        inv = 1.0 - a
                        row.append((int(br * inv + fr * a), int(bg_ * inv + fg_ * a), int(bb * inv + fb * a)))
            frame.append(row)
        frames.append(frame)
    return frames


_cache = {}


def _morph_progress(into):
    cycle = HOLD_40C3 + MORPH_SECONDS + HOLD_TRANS + MORPH_SECONDS
    phase = into % cycle
    if phase < HOLD_40C3:
        return 0.0
    if phase < HOLD_40C3 + MORPH_SECONDS:
        return (phase - HOLD_40C3) / MORPH_SECONDS
    if phase < HOLD_40C3 + MORPH_SECONDS + HOLD_TRANS:
        return 1.0
    return 1.0 - (phase - HOLD_40C3 - MORPH_SECONDS - HOLD_TRANS) / MORPH_SECONDS


def render(d, t, levels, into):
    """Smooth SDF liquid morph between the 40C3 logo and the 40C3 Transalpin Bahnhofsschild."""
    key = (d.rows, d.cols, d.ring)
    m = _morph_progress(into)

    if d.ring or d.rows < 20 or d.cols < 44:
        if key not in _cache:
            _cache[key] = _build_ring_frames(d.rows, d.cols)
        f_a, f_b = _cache[key]
        shift = int(into * 12) % d.cols
        if m <= 0.0:
            return [[row[(x + shift) % d.cols] for x in range(d.cols)] for row in f_a]
        if m >= 1.0:
            return [[row[(x + shift) % d.cols] for x in range(d.cols)] for row in f_b]
        u = _smootherstep(m)
        return [
            [tuple(int(c) for c in mix(f_a[y][(x + shift) % d.cols], f_b[y][(x + shift) % d.cols], u))
             for x in range(d.cols)]
            for y in range(d.rows)
        ]

    if key not in _cache:
        _cache[key] = _prebake_square(d.rows, d.cols, d.fps)
    frames = _cache[key]
    idx = min(len(frames) - 1, max(0, int(round(m * (len(frames) - 1)))))
    return frames[idx]
