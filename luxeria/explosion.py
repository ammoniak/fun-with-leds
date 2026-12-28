"""A nuclear explosion: flash, shock wave, flying debris, mushroom cloud, falling ash."""
import math

from luxeria.gfx import PERLIN, mix, scatter

EXPLOSION_SECONDS = 6.0   # length of the whole animation; the sound takes about 5
DEBRIS = 26               # pieces thrown out per explosion
GRAVITY = 20.0            # how fast they come down again
FLASH_LEVEL = 190         # 0-255; all pixels light up at once, so not full power
# One single flash that fades steadily: repeated flashing can be dangerous for some people.

FIRE = [(0, 0, 0), (110, 12, 0), (225, 60, 0), (255, 150, 15), (255, 225, 110), (255, 250, 220)]
SMOKE = (74, 52, 46)


def fire(heat):
    """Color of glowing gas, heat 0 (dark) to 1 (white-hot)."""
    pos = max(0.0, min(0.999, heat)) * (len(FIRE) - 1)
    return mix(FIRE[int(pos)], FIRE[int(pos) + 1], pos % 1)


class ExplosionScreen:
    """One mushroom cloud in the middle; two on the round display, whose shock waves meet in between."""

    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring
        self.unit = 24 / rows  # everything below is measured in pixels of a display with 24 rows
        self.centers = [cols // 4, cols // 4 + cols // 2] if ring else [(cols - 1) / 2]

    def across(self, x):
        """Horizontal distance to the nearest explosion, negative on its left."""
        offsets = [x - center for center in self.centers]
        if self.ring:
            offsets = [(o + self.cols / 2) % self.cols - self.cols / 2 for o in offsets]
        return min(offsets, key=abs) * self.unit

    def render(self, into):
        """Frame at `into` seconds after the start."""
        grow = 1 - math.exp(-max(0.0, into - 0.3) / 1.2)
        hot = math.exp(-into / 2.6)
        flash = max(0.0, 1 - into / 1.6) ** 2
        glow = math.exp(-into / 1.8)
        wave = (into - 0.4) * 26           # radius of the shock wave
        cap_height, cap_w, cap_h = 3 + 13 * grow, 3 + 11.5 * grow, 2.5 + 3.8 * grow
        tick = math.floor(into * 12)       # the ground shakes at first
        shake = 1.6 * max(0.0, 1 - into / 2.5) * self.unit
        shake_x, shake_y = (shake * (scatter(tick, i, 5) - 0.5) for i in (1, 2))
        columns = [self.across(x) for x in range(self.cols)]
        frame = []
        for y in range(self.rows):
            h = (self.rows - 1 - y) * self.unit + shake_y  # height above the ground
            row = []
            for x, dx in enumerate(columns):
                dx += shake_x
                # the sky glows around the fireball
                far = math.hypot(dx, h - cap_height)
                light = glow * max(0.0, 1 - far / 42)
                color = (150 * light, 46 * light, 14 * light)
                # cloud: cap, stem and the dust along the ground; `body` is above 0 inside
                cap = 1 - math.hypot(dx / cap_w, (h - cap_height) / (cap_h * (1 if h > cap_height else 0.75)))
                stem_w = 1.8 + 1.7 * grow + 5 * math.exp(-h / 2.2) * grow
                stem = 1 - abs(dx) / stem_w if h < cap_height else -1.0
                dust = 1 - math.hypot(dx / (4 + 19 * grow), h / (1.5 + 2.2 * grow))
                body = max(cap, 0.8 * stem, 0.7 * dust)
                if into > 0.2 and body > -0.35:
                    # x wraps with the nearest explosion, so the billows have no seam on the round display
                    billow = PERLIN.noise(dx * 0.23 + 40, h * 0.23 - into * 0.9, into * 0.35 + 7)
                    body += 0.45 * billow
                    if body > 0:
                        heat = hot * (0.5 + 0.75 * body) + 0.45 * billow * (0.35 + hot)
                        shade = 0.75 + 0.9 * billow
                        smoke = tuple(c * shade for c in SMOKE)
                        burning = fire(heat)
                        cloud = tuple(max(a, b) for a, b in zip(smoke, burning))
                        color = mix(color, cloud, min(1.0, body * 5))
                # shock wave, a thin bright shell
                if wave > 0:
                    edge = 1 - abs(math.hypot(dx, h) - wave) / 2.5
                    if edge > 0:
                        color = mix(color, (255, 235, 200), edge * max(0.0, 1 - wave / 75) * 0.85)
                # glowing ash drifts down at the end
                if into > 2.5:
                    fall = math.floor(y - into * 5 * (0.7 + 0.6 * scatter(x, 3, 1)))
                    if scatter(x, fall, 9) < 0.035:
                        color = mix(color, (255, 120, 30), min(1.0, (into - 2.5) / 1.5) * 0.7)
                if flash > 0:
                    color = mix(color, (FLASH_LEVEL, FLASH_LEVEL * 0.93, FLASH_LEVEL * 0.8), flash)
                row.append(tuple(max(0, min(255, int(c))) for c in color))
            frame.append(row)
        self.draw_debris(frame, into - 0.3)
        return frame

    def draw_debris(self, frame, flying):
        """Glowing pieces that fly off in arcs and cool down, `flying` seconds after they were thrown."""
        for number, center in enumerate(self.centers):
            for i in range(DEBRIS):
                speed_x, speed_y = (scatter(i, number, n) for n in (21, 22))
                speed_x = (6 + 24 * speed_x) * (1 if i % 2 else -1)
                speed_y = 10 + 19 * speed_y
                for age, strength in ((flying - 0.07, 0.4), (flying, 1.0)):  # a short tail, then the piece
                    height = 2 + speed_y * age - GRAVITY * age * age / 2
                    if age < 0 or height < 0:
                        continue
                    x = round(center + speed_x * age / self.unit)
                    y = self.rows - 1 - round(height / self.unit)
                    if self.ring:
                        x %= self.cols
                    if 0 <= x < self.cols and 0 <= y < self.rows:
                        glowing = fire(max(0.3, 0.95 - 0.25 * age))
                        frame[y][x] = tuple(int(c) for c in mix(frame[y][x], glowing, strength))
