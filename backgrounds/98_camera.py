"""Live camera picture; skipped while the camera can't be reached.

The camera films the round display from below. That one shows the text twice, white on black and
black on white, circling around it, which gives the picture some moving light and shadow.

Needs camera_secrets.py next to luxeria_display.py, with CAMERA_URL = "http://...". That file holds
the access key and is not in git; without it this background is left out.
"""
from camera_secrets import CAMERA_URL
from luxeria.camera import HEIGHT, WIDTH, Camera

SHOW_TEXT = False        # the big letters would hide most of the picture

RING_SPEED = 12          # pixels per second on the round display; one lap is 110 pixels
BRIGHT, DARK = (200, 200, 200), (0, 0, 0)

CAMERA = Camera(CAMERA_URL)


def ready():
    """Whether there is a recent picture; also keeps the camera connected."""
    return CAMERA.ready()


def render(d, t, levels, into):
    """The picture on the square display, the circling text on the round one."""
    if d.ring:
        moved = round(t * d.fps) * RING_SPEED // d.fps  # whole pixels, so every step is even
        half = d.cols // 2
        margin = (half - len(d.text_columns)) // 2
        frame = [[DARK] * d.cols for _ in range(d.rows)]
        for x in range(d.cols):
            inverted, place = divmod((x + moved) % d.cols, half)
            letters = d.text_columns[place - margin] if 0 <= place - margin < len(d.text_columns) else ()
            for y in range(d.rows):
                row = y - d.text_top
                lit = 0 <= row < len(letters) and letters[row]
                if bool(lit) != bool(inverted):
                    frame[y][x] = BRIGHT
        return frame
    picture = CAMERA.picture
    across = [int((x + 0.5) / d.cols * WIDTH) * 3 for x in range(d.cols)]
    frame = []
    for y in range(d.rows):
        row = int((y + 0.5) / d.rows * HEIGHT) * WIDTH * 3
        frame.append([(picture[row + x], picture[row + x + 1], picture[row + x + 2]) for x in across])
    return frame
