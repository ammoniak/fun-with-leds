"""Aurora: flowing green/blue/violet bands, like northern lights."""
from luxeria.gfx import NOISE_SPEED, PERLIN

# Aurora colors, blended along the noise: deep blue, teal, green, cyan, violet.
AURORA_PALETTE = [(10, 30, 120), (0, 140, 140), (40, 220, 90), (0, 180, 255), (140, 40, 220)]


def palette_color(palette, pos):
    """Blend between palette entries, pos in [0, 1] (wraps around)."""
    pos = (pos % 1.0) * len(palette)
    i = int(pos)
    k = pos - i
    a, b = palette[i % len(palette)], palette[(i + 1) % len(palette)]
    return tuple(a[c] + (b[c] - a[c]) * k for c in range(3))


def render(d, t, levels, into):
    """Flowing green/blue/violet bands with soft darker gaps, like northern lights."""
    frame = []
    for y in range(d.rows):
        z = t * NOISE_SPEED * 0.7 + d.row_z[y] * 0.66
        coords = d.coords[y]
        row = []
        for x in range(d.cols):
            cx, cy = coords[x]
            pos = 0.5 + 0.8 * PERLIN.noise(cx * 0.8, cy * 0.8, z)
            glow = 0.5 + 0.5 * PERLIN.noise(cx * 1.5 + 4.2, cy * 1.5 - 2.6, z * 1.6 + d.row_z[y] * 0.8)
            glow = 0.3 + 0.7 * glow * glow
            scale = levels[x] / 0.6 * glow  # levels are tuned around BACKGROUND_LEVEL 0.6
            r, g, b = palette_color(AURORA_PALETTE, pos)
            row.append((min(255, int(r * scale)), min(255, int(g * scale)), min(255, int(b * scale))))
        frame.append(row)
    return frame
