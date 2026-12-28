"""Helpers shared by the background animations: Perlin noise, color mixing, repeatable randomness."""
import math
import random

NOISE_SPEED = 0.08       # how fast the noise field evolves


class Perlin3D:
    """Classic improved Perlin noise, output roughly in [-1, 1]."""

    def __init__(self, seed=None):
        p = list(range(256))
        random.Random(seed).shuffle(p)
        self.p = p + p

    @staticmethod
    def _fade(t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    @staticmethod
    def _grad(h, x, y, z):
        h &= 15
        u = x if h < 8 else y
        v = y if h < 4 else (x if h in (12, 14) else z)
        return (u if h & 1 == 0 else -u) + (v if h & 2 == 0 else -v)

    def noise(self, x, y, z):
        p = self.p
        xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
        x, y, z = x - xi, y - yi, z - zi
        xi, yi, zi = xi & 255, yi & 255, zi & 255
        u, v, w = self._fade(x), self._fade(y), self._fade(z)
        a = p[xi] + yi
        aa, ab = p[a] + zi, p[a + 1] + zi
        b = p[xi + 1] + yi
        ba, bb = p[b] + zi, p[b + 1] + zi
        g = self._grad
        lerp = lambda t, a, b: a + t * (b - a)
        return lerp(w,
                    lerp(v, lerp(u, g(p[aa], x, y, z), g(p[ba], x - 1, y, z)),
                            lerp(u, g(p[ab], x, y - 1, z), g(p[bb], x - 1, y - 1, z))),
                    lerp(v, lerp(u, g(p[aa + 1], x, y, z - 1), g(p[ba + 1], x - 1, y, z - 1)),
                            lerp(u, g(p[ab + 1], x, y - 1, z - 1), g(p[bb + 1], x - 1, y - 1, z - 1))))


PERLIN = Perlin3D(seed=7)


def mix(a, b, k):
    """Color between a (k=0) and b (k=1)."""
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k)


def scatter(x, y, n):
    """Repeatable pseudo-random number in [0, 1) for a position and step."""
    h = (x * 374761393 + y * 668265263 + n * 1274126177 + 97) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65536


def text_light(level):
    """(brightness, boost) for a column: dimmed near white text, boost up to 1 behind black text."""
    return min(1.0, level / 0.75), max(0.0, min(1.0, (level - 0.6) / 0.3))


def motion_trail(columns, length, strength):
    """Motion blur for a shape moving left: (column, row, opacity) of the pixels just behind its lit ones.

    columns: booleans, column by column. The trail can reach up to `length` columns past the last one.
    """
    trail = []
    for i in range(len(columns) + length):
        for y in range(len(columns[0])):
            if i < len(columns) and columns[i][y]:
                continue
            # distance to the nearest lit pixel to the left, which passed here most recently
            distance = next((k for k in range(1, length + 1) if 0 <= i - k < len(columns) and columns[i - k][y]), None)
            if distance is not None:
                trail.append((i, y, strength * (1 - (distance - 1) / length) ** 2))
    return trail
