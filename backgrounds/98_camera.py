"""Live camera picture; skipped while the camera can't be reached.

The camera films the round display from below, so that one shows stripes circling around it, which
gives the picture some moving light and shadow.

Needs camera_secrets.py next to luxeria_display.py, with CAMERA_URL = "http://...". That file holds
the access key and is not in git; without it this background is left out.
"""
from camera_secrets import CAMERA_URL
from luxeria.camera import HEIGHT, WIDTH, Camera

SHOW_TEXT = False        # the big letters would hide most of the picture

STRIPES = 5              # bright stripes around the round display, with dark ones in between
STRIPE_SPEED = 24        # pixels per second; one lap is 110 pixels
BRIGHT, DARK = (200, 200, 200), (0, 0, 0)

CAMERA = Camera(CAMERA_URL)


def ready():
    """Whether there is a recent picture; also keeps the camera connected."""
    return CAMERA.ready()


def render(d, t, levels, into):
    """The picture on the square display, circling stripes on the round one."""
    if d.ring:
        moved = round(t * d.fps) * STRIPE_SPEED // d.fps  # whole pixels, so every step is even
        row = [BRIGHT if (x - moved) * STRIPES * 2 // d.cols % 2 == 0 else DARK for x in range(d.cols)]
        return [list(row) for _ in range(d.rows)]
    picture = CAMERA.picture
    across = [int((x + 0.5) / d.cols * WIDTH) * 3 for x in range(d.cols)]
    frame = []
    for y in range(d.rows):
        row = int((y + 0.5) / d.rows * HEIGHT) * WIDTH * 3
        frame.append([(picture[row + x], picture[row + x + 1], picture[row + x + 2]) for x in across])
    return frame
