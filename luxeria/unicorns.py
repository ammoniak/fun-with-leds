"""Pink fluffy unicorns dancing on rainbows. Shown while that song plays."""
import math

from luxeria.gfx import mix, scatter

BEATS_PER_SECOND = 2.1
RAINBOW = [(255, 0, 20), (255, 110, 0), (255, 225, 0), (0, 210, 40), (0, 90, 255), (150, 0, 230)]
RAINBOW_THIN = [(255, 0, 40), (255, 200, 0), (0, 110, 255)]
SKY_TOP, SKY_BOTTOM = (12, 6, 58), (44, 14, 92)
HEART = ["#.#", "###", ".#."]
# P pink fur, F fluffy light fur, 1-3 mane and tail, Y horn, K eye, C cheek, W hooves
COLORS = {"P": (255, 85, 165), "F": (255, 170, 215), "1": (255, 255, 255), "2": (185, 90, 255), "3": (60, 200, 255),
          "Y": (255, 205, 0), "K": (30, 0, 40), "C": (255, 30, 90), "W": (255, 240, 200)}

BODY = ["..............YY.",
        ".........F...YY..",
        ".......11PF.YY...",
        "......112PPPPP...",
        "......123PPKPPP..",
        ".22...231PPKPPPP.",
        "2112..312PCPPPPP.",
        "13312.123PPPPPP..",
        ".2213FPPPPPPP....",
        "..12FPPPPPPPP....",
        "...FFPPPPPPPF....",
        "...FPPPPPPPPF....",
        "...FFPFFPFFPF...."]
LEGS = [["...PP.PP..PP.PP..",
         "..WW..WW..WW..WW."],
        ["....PPPP..PPPP...",
         "....WWWW..WWWW..."]]
BODY_SMALL = ["........Y.",
              "......1FY.",
              "2....12PKP",
              "12PFPF1PPP",
              ".1PPPPPP.."]
LEGS_SMALL = [["..P.P.P.P."], ["...PP.PP.."]]


class UnicornScreen:
    """Two unicorns on a wavy rainbow; four small ones running around the round display."""

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the song began."""
        rows, cols, beats = self.rows, self.cols, into * BEATS_PER_SECOND
        frame = []
        for y in range(rows):
            sky = mix(SKY_TOP, SKY_BOTTOM, y / (rows - 1))
            row = []
            for x in range(cols):
                star = scatter(x, y, 4)
                glow = max(0.0, math.sin(into * (2 + 3 * star) + 400 * star)) if star < 0.05 else 0.0
                row.append(mix(sky, (255, 230, 255), glow * 0.8))
            frame.append(row)

        def put(x, y, color):
            if self.ring:
                x %= cols
            if 0 <= x < cols and 0 <= y < rows:
                frame[y][x] = color

        # rainbow; whole waves on the ring, so it joins up
        bands = RAINBOW_THIN if self.ring else RAINBOW
        waves = 2 * math.pi / cols * (0 if self.ring else 1.5)

        def ground(x):
            return rows - len(bands) + (0 if self.ring else round(1.4 * math.sin(x * waves - into * 2.2) - 0.6))

        for x in range(cols):
            shine = 0.8 + 0.2 * math.sin(2 * math.pi * 5 * x / cols - into * 7)
            for y in range(ground(x), rows):
                band = bands[min(len(bands) - 1, y - ground(x))]
                put(x, y, tuple(c * shine for c in band))

        # hearts float up
        count = 0 if self.ring else 5
        for i in range(count):
            age = into / 3.2 + i / count
            number, age = divmod(age, 1.0)
            left = int(scatter(i, 8, int(number)) * (cols - 3)) + round(math.sin(age * 7 + i))
            for dy, line in enumerate(HEART):
                for dx, c in enumerate(line):
                    if c == "#":
                        put(left + dx, round(16 - 19 * age) + dy, (255, 40, 110))

        # the dancers hop on every beat and turn around every four
        body, legs = (BODY_SMALL, LEGS_SMALL) if self.ring else (BODY, LEGS)
        width = len(body[0])
        dancers = 4 if self.ring else 2
        for i in range(dancers):
            own = beats + 0.5 * (i % 2)  # neighbors take turns
            hop = abs(math.sin(math.pi * own)) * (1 if self.ring else 3)
            if self.ring:
                left, mirrored = round(i * cols / dancers) + math.floor(into * 12), False
            else:
                left = 4 + i * 23 + round(1.5 * math.sin(math.pi * beats / 2))
                mirrored = (int(beats / 4) + i) % 2 == 1
            sprite = body + legs[1 if own % 1 > 0.25 and own % 1 < 0.75 else 0]
            top = ground(left + width // 2) - len(sprite) - round(hop) + (0 if self.ring else 1)
            for y, line in enumerate(sprite):
                for x, c in enumerate(line[::-1] if mirrored else line):
                    if c != ".":
                        put(left + x, top + y, COLORS[c])
        return [[tuple(int(c) for c in pixel) for pixel in row] for row in frame]
