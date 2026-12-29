"""Döner Orbit: a cat with a flying snack stand in space. The story and all pictures are in luxeria/orbit.py.

It takes 20 seconds, then the 40C3 stays. The round display shows it twice, on opposite sides.
"""
from luxeria import orbit

SHOW_TEXT = False


class Pixels:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.rows = [[(0, 0, 0)] * w for _ in range(h)]

    def rect(self, x, y, w, h, color):
        x, y = int(x // 1), int(y // 1)
        left, right = max(0, x), min(self.w, x + int(w))
        if right > left:
            for row in self.rows[max(0, y):max(0, y + int(h))]:
                row[left:right] = [color] * (right - left)


def render(d, t, levels, into):
    copies = 2 if d.ring else 1
    pixels = Pixels(d.cols // copies, d.rows)
    orbit.draw(pixels, into)
    return [row * copies for row in pixels.rows]
