"""Zugdurchfahrt mit Mensch auf dem Bahnsteig, dem der Nachsog
ganz zum Schluss Hut, Schal, Mantel und Hose wegzieht (für LuXeria 40C3 LED-Displays).
"""

import math

background_name = "zugdurchfahrt"
show_text = False

# Umgebung
SKY = (4, 6, 16)
STAR = (105, 120, 160)
GROUND = (16, 14, 18)
PLATFORM = (48, 50, 58)
PLATFORM_EDGE = (210, 185, 45)
RAIL = (75, 80, 90)
POLE = (55, 60, 70)
WIRE = (28, 32, 42)
WIND_STREAK = (145, 165, 200)

# Zug
LOCO_BODY = (195, 25, 30)
LOCO_STRIPE = (235, 235, 240)
LOCO_ROOF = (65, 68, 76)
HEADLIGHT = (255, 245, 180)
TAILLIGHT = (255, 30, 20)
CAR_BODY = (28, 65, 145)
CAR_STRIPE = (225, 230, 240)
CAR_WINDOW = (255, 215, 110)
CAR_WINDOW_DIM = (140, 110, 55)
WHEEL = (25, 25, 28)

# Mensch & Kleidung
SKIN = (245, 200, 165)
SKIN_SHADOW = (215, 168, 132)
HAIR = (90, 55, 30)
HAT = (35, 35, 45)
HAT_BAND = (210, 45, 45)
COAT = (40, 130, 120)
COAT_DARK = (25, 85, 80)
SCARF = (235, 65, 55)
PANTS = (35, 40, 65)
UNDERWEAR = (235, 235, 245)  # Cartoon-Boxershorts (weiß)
SHOES = (20, 18, 22)


def _clamp(v):
    return 0 if v < 0 else (255 if v > 255 else int(v))


def _set(frame, cols, rows, x, y, color):
    xi = int(x)
    yi = int(y)
    if 0 <= xi < cols and 0 <= yi < rows:
        frame[yi][xi] = (
            _clamp(color[0]),
            _clamp(color[1]),
            _clamp(color[2]),
        )


def _blend(c1, c2, alpha):
    inv = 1.0 - alpha
    return (
        _clamp(c1[0] * inv + c2[0] * alpha),
        _clamp(c1[1] * inv + c2[1] * alpha),
        _clamp(c1[2] * inv + c2[2] * alpha),
    )


def render(disp, t, levels=None, into=0.0):
    rows = disp.rows
    cols = disp.cols
    frame = [[SKY for _ in range(cols)] for _ in range(rows)]

    # 1. Sterne
    for i in range(16):
        sx = (i * 37 + 11) % cols
        sy = (i * 13 + 2) % max(1, rows // 2)
        twinkle = 0.55 + 0.45 * math.sin(t * 2.1 + i * 1.7)
        frame[sy][sx] = tuple(_clamp(c * twinkle) for c in STAR)

    # Dynamische Höhen für 48x24 (Square) und 110x9 (Ring)
    if rows >= 14:
        platform_y = rows - 4
        rail_y = rows - 5
        body_h = 8
    else:
        platform_y = rows - 1
        rail_y = rows - 2
        body_h = 4
    body_top = max(1, rail_y - body_h)

    # 2. Oberleitung
    if rows >= 14:
        wire_y = max(0, body_top - 2)
        for x in range(cols):
            frame[wire_y][x] = WIRE
        for mx in range(8, cols, 22):
            for y in range(wire_y, rail_y):
                _set(frame, cols, rows, mx, y, POLE)

    # 3. Gleis
    for x in range(cols):
        frame[rail_y][x] = RAIL

    # 4. Zug-Position
    speed = 32.0
    car_len = 13 if cols >= 40 else 8
    num_cars = 4
    gap = 1
    loco_len = 12 if cols >= 40 else 8
    total_len = loco_len + gap + num_cars * (car_len + gap)
    cycle_len = total_len + cols + 68  # etwas mehr Pause nach der Durchfahrt

    head_x = (t * speed) % cycle_len - 20
    tail_x = head_x - total_len

    px = max(6, cols // 4)

    # Windstärke (0 = ruhig, 1 = voller Fahrtwind)
    if head_x < px - 10:
        wind = 0.0
    elif head_x < px:
        wind = (head_x - (px - 10)) / 10.0
    elif tail_x <= px + 14:
        wind = 1.0
    elif tail_x < px + 30:
        wind = max(0.0, 1.0 - (tail_x - (px + 14)) / 16.0)
    else:
        wind = 0.0

    # NEU: Kleider fliegen erst ganz zum Schluss weg, wenn das Zugende (tail_x) am Menschen vorbei ist
    blow_progress = max(0.0, tail_x - (px - 4))

    # 5. Zug zeichnen (Lok + Wagen)
    lx0 = int(head_x - loco_len)
    lx1 = int(head_x)
    for x in range(lx0, lx1):
        if 0 <= x < cols:
            for y in range(body_top, rail_y):
                if y == body_top:
                    c = LOCO_ROOF
                elif y == body_top + body_h // 2:
                    c = LOCO_STRIPE
                else:
                    c = LOCO_BODY
                _set(frame, cols, rows, x, y, c)
            if x >= lx1 - 3 and body_top + 1 < rail_y - 1:
                _set(frame, cols, rows, x, body_top + 1, CAR_WINDOW)
            if x in (lx0 + 1, lx0 + 2, lx1 - 3, lx1 - 2):
                _set(frame, cols, rows, x, rail_y - 1, WHEEL)

    for dy in (1, max(1, body_h - 2)):
        _set(frame, cols, rows, lx1 - 1, body_top + dy, HEADLIGHT)
    for beam_dx in range(1, 10):
        bx = lx1 - 1 + beam_dx
        if 0 <= bx < cols:
            alpha = max(0.0, 0.50 - beam_dx * 0.05)
            for by in range(max(0, body_top + 1), rail_y):
                frame[by][bx] = _blend(frame[by][bx], HEADLIGHT, alpha)

    cur_right = lx0 - gap
    for ci in range(num_cars):
        cx0 = cur_right - car_len
        cx1 = cur_right
        for x in range(cx0, cx1):
            if 0 <= x < cols:
                for y in range(body_top, rail_y):
                    if y == body_top:
                        c = LOCO_ROOF
                    elif y == body_top + max(1, body_h - 2):
                        c = CAR_STRIPE
                    else:
                        c = CAR_BODY
                    _set(frame, cols, rows, x, y, c)
                if body_h >= 5:
                    win_y = body_top + 2
                    if (x - cx0) % 3 in (1, 2) and cx0 + 1 <= x <= cx1 - 2:
                        wcol = CAR_WINDOW if ((ci + x) % 7 != 0) else CAR_WINDOW_DIM
                        _set(frame, cols, rows, x, win_y, wcol)
                        if body_h >= 8:
                            _set(frame, cols, rows, x, win_y + 1, wcol)
                if x in (cx0 + 1, cx1 - 2):
                    _set(frame, cols, rows, x, rail_y - 1, WHEEL)
        _set(frame, cols, rows, cx1, rail_y - 2, (45, 45, 50))
        cur_right = cx0 - gap

    last_tail = int(cur_right + gap)
    _set(frame, cols, rows, last_tail, body_top + 2, TAILLIGHT)
    if body_h >= 6:
        _set(frame, cols, rows, last_tail, body_top + 3, TAILLIGHT)

    # 6. Bahnsteig im Vordergrund
    for x in range(cols):
        if rows >= 14:
            _set(frame, cols, rows, x, platform_y, PLATFORM_EDGE if (x % 2 == 0) else PLATFORM)
            for y in range(platform_y + 1, rows):
                _set(frame, cols, rows, x, y, PLATFORM if y == platform_y + 1 else GROUND)
        else:
            _set(frame, cols, rows, x, platform_y, PLATFORM_EDGE if (x % 4 == 0) else PLATFORM)

    # 7. Windlinien
    if wind > 0.15:
        for i in range(10):
            wx = int((t * (speed * 1.45) + i * 17) % (cols + 10)) - 5
            wy = (i * 5 + int(platform_y - 10)) % max(1, rows)
            for dx in range(int(2 + wind * 5)):
                if 0 <= wx - dx < cols and 0 <= wy < rows:
                    frame[wy][wx - dx] = _blend(frame[wy][wx - dx], WIND_STREAK, 0.35 * wind)

    # 8. Mensch auf dem Bahnsteig
    foot_y = platform_y - 1 if rows >= 14 else platform_y
    if rows >= 14:
        lean = 1 if wind > 0.6 else 0
        torso_x = px - lean
        head_x = torso_x + 1
        head_y = foot_y - 8
        flutter = int(round(math.sin(t * 26.0)))

        # Schwellenwerte für den Nachsog ganz zum Schluss
        hat_gone = blow_progress > 0.0
        scarf_gone = blow_progress > 2.5
        coat_gone = blow_progress > 5.5
        pants_gone = blow_progress > 8.5

        # Beine / Schuhe
        _set(frame, cols, rows, px, foot_y, SHOES)
        _set(frame, cols, rows, px + 2, foot_y, SHOES)
        if not pants_gone:
            _set(frame, cols, rows, px, foot_y - 1, PANTS)
            _set(frame, cols, rows, px + 2, foot_y - 1, PANTS)
            _set(frame, cols, rows, px, foot_y - 2, PANTS)
            _set(frame, cols, rows, px + 1, foot_y - 2, PANTS)
        else:
            _set(frame, cols, rows, px, foot_y - 1, SKIN)
            _set(frame, cols, rows, px + 2, foot_y - 1, SKIN)
            _set(frame, cols, rows, px, foot_y - 2, UNDERWEAR)
            _set(frame, cols, rows, px + 1, foot_y - 2, UNDERWEAR)
            _set(frame, cols, rows, px + 2, foot_y - 2, UNDERWEAR)

        # Torso (Mantel flattert während Zugfahrt, fliegt erst ganz am Schluss weg)
        for y in range(foot_y - 6, foot_y - 2):
            if not coat_gone:
                _set(frame, cols, rows, torso_x, y, COAT)
                _set(frame, cols, rows, torso_x + 1, y, COAT)
                _set(frame, cols, rows, torso_x + 2, y, COAT_DARK)
            else:
                _set(frame, cols, rows, torso_x, y, SKIN)
                _set(frame, cols, rows, torso_x + 1, y, SKIN)
                _set(frame, cols, rows, torso_x + 2, y, SKIN_SHADOW)

        if not coat_gone and wind > 0.2:
            tail_len = int(wind * 4)
            for dx in range(1, tail_len + 1):
                wy = foot_y - 3 - (dx // 3) + (flutter if dx > 1 else 0)
                _set(frame, cols, rows, torso_x + 2 + dx, wy, COAT if dx % 2 == 0 else COAT_DARK)

        # Kopf
        _set(frame, cols, rows, head_x, head_y, SKIN)
        _set(frame, cols, rows, head_x + 1, head_y, SKIN)
        _set(frame, cols, rows, head_x, head_y + 1, SKIN)
        _set(frame, cols, rows, head_x + 1, head_y + 1, SKIN)
        _set(frame, cols, rows, head_x, head_y - 1, HAIR)
        _set(frame, cols, rows, head_x + 1, head_y - 1, HAIR)

        # Wegfliegende Kleidungsstücke (starten erst beim Nachsog)
        if not hat_gone:
            _set(frame, cols, rows, head_x - 1, head_y - 1, HAT)
            _set(frame, cols, rows, head_x, head_y - 2, HAT)
            _set(frame, cols, rows, head_x + 1, head_y - 2, HAT)
            _set(frame, cols, rows, head_x + 2, head_y - 1, HAT)
            _set(frame, cols, rows, head_x, head_y - 1, HAT_BAND)
        else:
            d = blow_progress * 1.35
            hx = int(head_x + d)
            hy = int(head_y - 2 - math.sin(d * 0.25) * 2.5)
            _set(frame, cols, rows, hx - 1, hy + 1, HAT)
            _set(frame, cols, rows, hx, hy, HAT)
            _set(frame, cols, rows, hx + 1, hy, HAT)
            _set(frame, cols, rows, hx + 2, hy + 1, HAT)
            _set(frame, cols, rows, hx, hy + 1, HAT_BAND)

        if not scarf_gone:
            scarf_y = foot_y - 6
            _set(frame, cols, rows, torso_x, scarf_y, SCARF)
            _set(frame, cols, rows, torso_x + 1, scarf_y, SCARF)
            if wind < 0.2:
                _set(frame, cols, rows, torso_x + 1, scarf_y + 1, SCARF)
            else:
                for dx in range(1, int(2 + wind * 6)):
                    sy = scarf_y + int(round(math.sin(t * 28.0 + dx * 0.9)))
                    _set(frame, cols, rows, torso_x + 1 + dx, sy, SCARF)
        else:
            d = (blow_progress - 2.5) * 1.25
            sx = int(torso_x + 2 + d)
            sy = int(foot_y - 6 + math.sin(d * 0.35) * 2.0)
            for dx in range(4):
                _set(frame, cols, rows, sx + dx, sy + int(round(math.sin(t * 24.0 + dx))), SCARF)

        if coat_gone:
            d = (blow_progress - 5.5) * 1.15
            cx = int(torso_x + 2 + d)
            cy = int(foot_y - 5 + math.cos(d * 0.28) * 1.8)
            for dy in range(3):
                for dx in range(3):
                    _set(frame, cols, rows, cx + dx, cy + dy, COAT if (dx + dy) % 2 == 0 else COAT_DARK)

        if pants_gone:
            d = (blow_progress - 8.5) * 1.05
            ptx = int(px + 2 + d)
            pty = int(foot_y - 2 + math.sin(d * 0.3) * 1.5)
            _set(frame, cols, rows, ptx, pty, PANTS)
            _set(frame, cols, rows, ptx + 1, pty, PANTS)
            _set(frame, cols, rows, ptx, pty + 1, PANTS)
            _set(frame, cols, rows, ptx + 2, pty + 1, PANTS)
    else:
        # Kompakte Version für den 9px hohen LED-Ring
        _set(frame, cols, rows, px, foot_y - 1, UNDERWEAR if blow_progress > 8.5 else PANTS)
        _set(frame, cols, rows, px, foot_y - 2, SKIN if blow_progress > 5.5 else COAT)
        _set(frame, cols, rows, px, foot_y - 3, SKIN)
        if blow_progress > 5.5:
            dx = int((blow_progress - 5.5) * 1.1)
            _set(frame, cols, rows, px + dx, foot_y - 2, COAT)
        if blow_progress > 8.5:
            dx = int((blow_progress - 8.5) * 1.0)
            _set(frame, cols, rows, px + dx, foot_y - 1, PANTS)

    return frame


def __call__(disp, t, levels=None, into=0.0):
    return render(disp, t, levels, into)
