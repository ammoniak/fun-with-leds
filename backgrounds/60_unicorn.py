"""Unicorn: turns green, then pukes a rainbow; repeats every UNICORN_PERIOD seconds."""
import math

from luxeria.gfx import mix, scatter, text_light

UNICORN_PERIOD = 7.5
UNICORN_QUEASY = 1.5         # seconds before the rainbow comes
UNICORN_PUKE = 4.8           # seconds it keeps coming
RAINBOW = [(255, 0, 20), (255, 110, 0), (255, 225, 0), (0, 210, 40), (0, 90, 255), (150, 0, 230)]
DAY_TOP, DAY_BOTTOM, CLOUD = (10, 50, 160), (40, 95, 190), (110, 130, 175)
QUEASY = (110, 200, 60)
UNICORN_COLORS = {"W": (245, 240, 250), "S": (190, 180, 205), "Y": (255, 190, 0), "K": (25, 10, 40), "P": (255, 130, 170),
                  "T": (150, 0, 40), "1": (255, 60, 160), "2": (190, 70, 240), "3": (70, 120, 255), "4": (40, 210, 220)}
UNICORN = ["..............Y.....",
           ".............YY.....",
           ".....W......YY......",
           "....WPW....YY.......",
           "..11WPWW..YY........",
           ".112WWWWWWWW........",
           "1122WWWWWWWWW.......",
           "1223WWWWWKKWWW......",
           "1233WWWWWKKWWWWW....",
           "2233WWWWWWWWWWWWWW..",
           "2334WWWWWWWWWWWWWKW.",
           "3344WWWPPWWWWWWWWWW.",
           "3441WWWPPWWWWWWWWW..",
           "4411WWWWWWWWWTTTTT..",
           "4112WWWWWWWWTTTTT...",
           "1122SWWWWWWWWWWWS...",
           "1223SWWWWWWSSSSS....",
           "2233SWWWWWWS........",
           "2334SWWWWWS.........",
           "3344SWWWWWS.........",
           "3441SWWWWWS.........",
           "4411SWWWWWWS........",
           "4112SWWWWWWS........",
           "1122SWWWWWWWS......."]
UNICORN_SMALL = ["..........Y..",
                 "...W.....Y...",
                 ".1WWW...Y....",
                 "12WWWWWW.....",
                 "23WWWKWWWW...",
                 "34WWWWWWWWW..",
                 "41WPPWWWTTT..",
                 "12WWWWWTTT...",
                 "23SWWWSSSS..."]


def render(d, t, levels, into):
    """A queasy unicorn puking a rainbow; on the ring the rainbow runs all the way around."""
    rows, cols = d.rows, d.cols
    phase = into % UNICORN_PERIOD
    since = phase - UNICORN_QUEASY
    puking = 0 <= since < UNICORN_PUKE
    if since < 0:
        sick = phase / UNICORN_QUEASY
    else:
        sick = max(0.0, 1 - since)
    light = [text_light(level) for level in levels]

    # Sky with a few drifting clouds; whole waves, so they join up around the ring.
    waves = 2 * math.pi / cols * (5 if d.ring else 2)
    frame = []
    for y in range(rows):
        sky = mix(DAY_TOP, DAY_BOTTOM, y / (rows - 1))
        height = math.sin(y * 0.55 + 1)
        frame.append([mix(sky, CLOUD, max(0.0, math.sin(x * waves + t * 0.4 + y * 0.12) * height - 0.35)) for x in range(cols)])

    sprite = UNICORN_SMALL if d.ring else UNICORN
    left = 1 + (int(t * 12) % 2 if sick > 0.5 else 0)  # shivers just before
    mouth_x, mouth_y = 1 + (10 if d.ring else 17), 7.0 if d.ring else 14.0
    # The rainbow leaves the mouth as a thin jet, widens, and flows on along the bottom (or around the ring).
    speed, reach = (62, cols - 11) if d.ring else (30, cols - mouth_x)
    front, back = since * speed, (since - UNICORN_PUKE) * speed
    fall, end_y, end_size = (12, 4.5, 6.0) if d.ring else (17, rows - 6.5, 11.0)
    for along in range(max(0, int(back)), min(reach, int(front) + 1)) if since > 0 else ():
        k = min(1.0, along / fall)
        wobble = math.sin(along * 0.35 - t * 9) * (0.6 if d.ring else 0.9) * k
        size = 2 + (end_size - 2) * k ** 0.7
        top = mouth_y + (end_y - mouth_y) * k * k + wobble - size / 2
        shine = 0.86 + 0.14 * math.sin(along * 0.7 - t * 14)
        x = (mouth_x + along) % cols
        for y in range(max(0, round(top)), min(rows, round(top + size))):
            band = RAINBOW[max(0, min(5, int((y + 0.5 - top) / size * 6)))]
            frame[y][x] = (band[0] * shine, band[1] * shine, band[2] * shine)
    # Droplets flying ahead of the front.
    if puking and front < reach:
        for i in range(8):
            x = int(mouth_x + front + 1 + 5 * scatter(i, 1, int(t * 10) % 997))
            y = int(end_y + (scatter(i, 2, int(t * 10) % 997) - 0.5) * (end_size + 3))
            if x < cols and 0 <= y < rows:
                frame[y][x] = RAINBOW[i % 6]

    for y, line in enumerate(sprite):
        for x, c in enumerate(line):
            if c == "." or y >= rows:
                continue
            if c == "T" and not puking:
                c = "S"  # mouth closed
            color = UNICORN_COLORS[c]
            if c in "WSP":
                color = mix(color, QUEASY, 0.75 * sick * min(1.0, x / len(line) * 1.6))
            frame[y][(left + x) % cols] = color
    return [[(int(r * s), int(g * s), int(b * s)) for (r, g, b), (s, _) in zip(row, light)] for row in frame]
