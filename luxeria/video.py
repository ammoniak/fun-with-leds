"""Play a 30-second RGB clip on the panel and scroll its title around the ring."""
from pathlib import Path
from struct import iter_unpack

WIDTH, HEIGHT, FPS = 48, 24, 24
FRAME_SIZE = WIDTH * HEIGHT * 3


def video_background(filename, title):
    video = Path(filename).with_suffix(".rgb").read_bytes()
    if len(video) != 30 * FPS * FRAME_SIZE:
        raise ValueError("Expected 30 seconds of 48x24 RGB at 24 fps")

    def render(d, t, levels, into):
        # Hold the last frame during the crossfade into the next background.
        number = max(0, min(round(into * FPS), len(video) // FRAME_SIZE - 1))
        start = number * FRAME_SIZE
        pixels = list(iter_unpack("BBB", video[start:start + FRAME_SIZE]))
        if not d.ring:
            return [pixels[i:i + WIDTH] for i in range(0, len(pixels), WIDTH)]

        # Each half of the ring holds a title and a 16x8 thumbnail.
        frame = [[(4, 9, 32)] * d.cols for _ in range(d.rows)]
        shift = int(into * d.scroll_speed)
        gap = (d.cols // 2 - len(title[0]) - 16) // 2
        for left, color in [(shift, (255, 195, 32)), (shift + d.cols // 2, (120, 205, 255))]:
            for y, line in enumerate(title):
                for x, letter in enumerate(line):
                    if letter == "#":
                        frame[y + 1][(left + x) % d.cols] = color
            thumb = left + len(title[0]) + gap
            for y in range(8):
                for x in range(16):
                    frame[y][(thumb + x) % d.cols] = pixels[(3 * y + 1) * WIDTH + 3 * x + 1]
        return frame

    return render
