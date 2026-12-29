#!/usr/bin/env python3
"""Render a background or sound animation as an animated GIF, without any LED display.

    pip install pillow
    python preview.py                      list the backgrounds
    python preview.py unicorn              30 seconds of a background -> preview_unicorn.gif
    python preview.py --sound Explosion    what the displays show while that clip plays

The square display is on top, the round one below, unrolled. Nothing is sent to the displays.
"""
import argparse
import re
import time

import luxeria_display as show
from luxeria import speaker

SQUARE_ZOOM, RING_ZOOM, MARGIN = 12, 6, 6


def picture(image, frame, zoom):
    small = image.new("RGB", (len(frame[0]), len(frame)))
    small.putdata([tuple(pixel) for row in frame for pixel in row])
    return small.resize((small.width * zoom, small.height * zoom), image.NEAREST)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("background", nargs="?", help="name of the background, without number and .py")
    parser.add_argument("--sound", help="name of a clip on the loudspeaker, or live, message, @fahrplan")
    parser.add_argument("--seconds", type=float, default=show.BACKGROUND_INTERVAL)
    parser.add_argument("--fps", type=float, default=12.5, help="the displays run at %g" % show.MAX_FPS)
    parser.add_argument("-o", "--output", help="file name of the GIF")
    args = parser.parse_args()
    if not args.background and not args.sound:
        return  # the names were printed when the backgrounds were loaded
    try:
        from PIL import Image
    except ImportError:
        parser.exit(1, "This needs Pillow: pip install pillow\n")

    name, sound = args.background, args.sound
    if sound:
        if sound not in speaker.VOICES and not sound.startswith(("@", "clip:")):
            sound = "clip:" + sound
        name = speaker.background_for(sound)
    background = next((b for b in show.BACKGROUNDS if b.background_name == name), None)
    if background is None and (name or not sound):
        parser.exit(1, f"There is no background {name!r}, or it could not be loaded (see above).\n")
    if background and background.ready:  # e.g. the camera needs a moment to connect
        until = time.time() + 5
        while not background.ready() and time.time() < until:
            time.sleep(0.1)

    displays = sorted((show.Display(**config) for config in show.DISPLAYS), key=lambda d: d.ring)
    zooms = [RING_ZOOM if d.ring else SQUARE_ZOOM for d in displays]
    width = max(d.cols * zoom for d, zoom in zip(displays, zooms)) + 2 * MARGIN
    height = sum(d.rows * zoom + MARGIN for d, zoom in zip(displays, zooms)) + MARGIN
    # A turn of this background on the shared clock, so the text is where it would really be.
    cycle = len(show.BACKGROUNDS) * show.BACKGROUND_INTERVAL
    start = 1000 * cycle + (show.BACKGROUNDS.index(background) * show.BACKGROUND_INTERVAL if background else 0)
    images = []
    for number in range(max(1, round(args.seconds * args.fps))):
        into = number / args.fps
        t = start + into
        image, top = Image.new("RGB", (width, height), (45, 45, 45)), MARGIN
        for d, zoom in zip(displays, zooms):
            if background:
                frame = background(d, t, d.column_levels(t), into)
                if background.show_text and not sound:
                    d.draw_text(frame, t)
            else:
                frame = d.speaker_screen.render(t, sound, start)
            image.paste(picture(Image, frame, zoom), ((width - d.cols * zoom) // 2, top))
            top += d.rows * zoom + MARGIN
        images.append(image.quantize(128, dither=Image.Dither.NONE))
    output = args.output or "preview_%s.gif" % re.sub(r"\W+", "_", args.sound or name).strip("_")
    images[0].save(output, save_all=True, append_images=images[1:], duration=round(1000 / args.fps), loop=0)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
