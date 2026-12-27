"""Rainbow whose hue is warped by slowly evolving Perlin noise."""
import colorsys

from luxeria.gfx import NOISE_SPEED, PERLIN

HUE_DRIFT = 0.015        # full hue cycles per second


def render(d, t, levels, into):
    """Rainbow whose hue is warped by slowly evolving Perlin noise."""
    frame = []
    drift = t * HUE_DRIFT
    for y in range(d.rows):
        z = t * NOISE_SPEED + d.row_z[y]
        coords, hue_pos = d.coords[y], d.hue_pos[y]
        row = []
        for x in range(d.cols):
            cx, cy = coords[x]
            n = PERLIN.noise(cx, cy, z)
            hue = (hue_pos[x] + drift + n * 0.6) % 1.0
            value = levels[x] * (0.75 + 0.25 * PERLIN.noise(cx + 9.1, cy + 3.7, z * 1.3))
            r, g, b = colorsys.hsv_to_rgb(hue, 1.0, value)
            row.append((int(r * 255), int(g * 255), int(b * 255)))
        frame.append(row)
    return frame
