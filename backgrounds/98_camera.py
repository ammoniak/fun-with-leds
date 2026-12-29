"""Live camera picture; snow like on an old TV while the camera can't be reached.

Needs camera_secrets.py next to luxeria_display.py, with CAMERA_URL = "http://...". That file holds
the access key and is not in git; without it this background is left out.
"""
from camera_secrets import CAMERA_URL
from luxeria.camera import HEIGHT, WIDTH, Camera
from luxeria.gfx import scatter

SHOW_TEXT = False        # the big letters would hide most of the picture

CAMERA = Camera(CAMERA_URL)


def render(d, t, levels, into):
    """The picture; the round display shows it twice, once mirrored, so that it joins up."""
    picture = CAMERA.latest()
    if picture is None:
        tick = int(t * 12) % 9973
        return [[(int(70 * scatter(x, y, tick)),) * 3 for x in range(d.cols)] for y in range(d.rows)]
    across = []
    for x in range(d.cols):
        place = (x + 0.5) / d.cols
        if d.ring:
            place = 1 - abs(2 * place - 1)
        across.append(int(place * WIDTH) * 3)
    frame = []
    for y in range(d.rows):
        row = int((y + 0.5) / d.rows * HEIGHT) * WIDTH * 3
        frame.append([(picture[row + x], picture[row + x + 1], picture[row + x + 2]) for x in across])
    return frame
