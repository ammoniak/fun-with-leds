"""Stream "Luxeria" animations to the LED displays over UDP.

Each display gets one packet per frame: rows x cols x 3 bytes (R, G, B),
sent row by row, pixel by pixel. All displays are driven from one loop with the
same clock, so their backgrounds switch together every BACKGROUND_INTERVAL seconds.
The schedule follows the wall clock, so it stays in step across restarts.

The backgrounds are the files in backgrounds/, shown in the order of their file names
(see backgrounds/README.md). The rest is in the luxeria package: font.py (pixel font),
gfx.py (helpers for the animations), speaker.py
(sound waves while the loudspeaker plays) and loader.py (reads the backgrounds).

For local development, --host 127.0.0.1 sends everything to emulator.py instead of the displays.
"""
import argparse
import math
import os
import socket
import time
import traceback

from luxeria import speaker
from luxeria.font import render_text
from luxeria.gfx import mix, motion_trail
from luxeria.loader import load_backgrounds

# ring=True: the pixels wrap around (round display), so noise and text wrap seamlessly.
# text_scale: each font pixel becomes text_scale x text_scale display pixels.
# black_widen: pixels added to the right of every black stroke. While the text scrolls, the eye blends
# successive frames, which makes light strokes wider and dark ones narrower by the pixels moved per frame.
DISPLAYS = [
    dict(name="round", host="151.218.14.87", port=54321, rows=9, cols=110, ring=True, text_scale=1),
    dict(name="square", host="151.218.14.75", port=54321, rows=24, cols=48, ring=False, text_scale=2, black_widen=1),
]
MAX_FPS = 24

TEXT = "Luxeria"
TEXT_COLORS = [(255, 255, 255), (0, 0, 0)]  # one copy per color, spread evenly along the scroll
TEXT_SHIFT = [0, -1]     # display pixels to move each copy from its even spacing; negative = left
# Font pixels per second (sign sets direction). Keep SCROLL_SPEED * text_scale a divisor of
# MAX_FPS (e.g. 12 at 24 fps: one step every 2 frames), otherwise the steps come unevenly.
SCROLL_SPEED = -12.0
TEXT_GAP = 12            # flat displays: font pixels between the end of one copy and the next
# Motion blur: letters leave a short fading trail but stay sharp themselves. Also used by the station sign.
TEXT_BLUR_EVERY = 3      # on every n-th pass of each copy; 1 = always, 0 = never
TEXT_BLUR_LENGTH = 6     # font pixels
TEXT_BLUR_STRENGTH = 0.22  # right behind a letter, 0-1
TEXT_BLUR_STRENGTH_BLACK = 0.45  # the same for black text, whose trail is harder to see
BACKGROUND_LEVEL = 0.6   # middle ground so both white and black text stand out
# Background level right behind a copy, per text color; colors not listed use BACKGROUND_LEVEL.
TEXT_BACKGROUND = {(255, 255, 255): 0.3, (0, 0, 0): 0.9}
TEXT_BACKGROUND_FADE = 6  # font pixels over which that level blends back into BACKGROUND_LEVEL
BACKGROUND_INTERVAL = 30.0  # seconds each background is shown before switching to the next
BACKGROUND_CROSSFADE = 3.0  # seconds to blend from one background into the next
READY_AHEAD = 8.0          # seconds before its turn to check whether e.g. the camera is there

BACKGROUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backgrounds")

EPOCH = 1767225600  # 2026-01-01 UTC; keeps the clock-based time values small

SPEAKER = speaker.SpeakerWatch(speaker.SPEAKER_LINK, lambda: time.time() - EPOCH)
BACKGROUNDS = load_backgrounds(BACKGROUND_DIR)
SKIPPED = {}  # background -> (start of the turn it is skipped in, time it was not ready; -inf if it is broken)
BROKEN_SOUNDS = set()  # (sound, when it began) whose animation failed


class Display:
    """Geometry and text layout of one display."""

    RING_RADIUS = 1.6   # noise-space radius of the round display
    FLAT_SCALE = 0.09   # noise-space units per pixel on a flat display (similar detail as the ring)

    def __init__(self, name, host, port, rows, cols, ring, text_scale, black_widen=0):
        self.name, self.addr = name, (host, port)
        self.rows, self.cols, self.ring = rows, cols, ring
        # Noise coordinates per pixel: (nx, ny) plus a per-row offset along z.
        if ring:
            circle = [(math.cos(2 * math.pi * x / cols) * self.RING_RADIUS,
                       math.sin(2 * math.pi * x / cols) * self.RING_RADIUS) for x in range(cols)]
            self.coords = [circle for _ in range(rows)]
            self.row_z = [y * 0.12 for y in range(rows)]
            self.hue_pos = [[x / cols for x in range(cols)] for _ in range(rows)]
        else:
            s = self.FLAT_SCALE
            self.coords = [[(x * s, y * s) for x in range(cols)] for y in range(rows)]
            self.row_z = [0.0] * rows
            self.hue_pos = [[0.7 * x / cols + 0.3 * y / rows for x in range(cols)] for y in range(rows)]
        # Text: copies laid out along a looping strip; screen column x shows strip position x.
        self.text_scale = text_scale
        self.fps, self.scroll_speed = MAX_FPS, SCROLL_SPEED  # for backgrounds that move in step with the text
        self.text_columns = render_text(TEXT, text_scale)
        self.black_columns = [[any(lit) for lit in zip(*self.text_columns[max(0, i - black_widen):i + 1])]
                              for i in range(len(self.text_columns))]
        self.blur_length, self.blur_strength = TEXT_BLUR_LENGTH * text_scale, TEXT_BLUR_STRENGTH
        self.trails = {key: [motion_trail(columns, length, strength) for length in range(self.blur_length + 1)]
                       for key, columns, strength in (("black", self.black_columns, TEXT_BLUR_STRENGTH_BLACK),
                                                      ("other", self.text_columns, TEXT_BLUR_STRENGTH))}
        self.text_top = (rows - 7 * text_scale) // 2
        width = len(self.text_columns)
        self.strip = cols if ring else len(TEXT_COLORS) * (width + TEXT_GAP * text_scale)
        self.speaker_screen = speaker.SpeakerScreen(rows, cols, ring)

    def trail_length(self, position, loop, offset=0):
        """Motion blur in pixels for something that scrolls left around a loop, 0 on most passes.

        A pass starts at position 0. The trail grows and shrinks there one pixel per step.
        """
        number, left = divmod(position, loop)
        if not TEXT_BLUR_EVERY or (number + offset) % TEXT_BLUR_EVERY:
            return 0
        return min(self.blur_length, left, loop - left)

    def text_starts(self, t):
        """Strip position of each text copy's first column, paired with its color."""
        # Position from the frame number, not the exact time, so every frame steps evenly.
        frame = round(t * MAX_FPS)
        offset = math.floor(frame * SCROLL_SPEED * self.text_scale / MAX_FPS)
        return [(offset + copy * self.strip // len(TEXT_COLORS) + shift, color)
                for copy, (color, shift) in enumerate(zip(TEXT_COLORS, TEXT_SHIFT))]

    def column_levels(self, t):
        """Background brightness per column, darker/lighter behind copies listed in TEXT_BACKGROUND."""
        levels = [BACKGROUND_LEVEL] * self.cols
        width, strip = len(self.text_columns), self.strip
        fade = TEXT_BACKGROUND_FADE * self.text_scale
        for start, color in self.text_starts(t):
            target = TEXT_BACKGROUND.get(color)
            if target is None:
                continue
            for x in range(self.cols):
                # distance along the looping strip from column x to the copy's span
                d = (x - start) % strip
                dist = 0 if d < width else min(d - width + 1, strip - d)
                if dist <= fade:
                    k = dist / (fade + 1)
                    k = k * k * (3 - 2 * k)  # smoothstep
                    levels[x] = target + (levels[x] - target) * k
        return levels

    def draw_text(self, frame, t):
        """Overlay each text copy; columns that scroll off the screen wrap via the strip."""
        for copy, (start, color) in enumerate(self.text_starts(t)):
            trails = self.trails["black" if color == (0, 0, 0) else "other"]
            # On flat displays a pass starts when the copy comes in from the right, so nothing changes in view.
            for i, y, opacity in trails[self.trail_length(start - self.cols, self.strip, copy)]:
                x = (start + i) % self.strip
                if x < self.cols:
                    row = frame[self.text_top + y]
                    row[x] = tuple(int(c) for c in mix(row[x], color, opacity))
            for i, column in enumerate(self.black_columns if color == (0, 0, 0) else self.text_columns):
                x = (start + i) % self.strip
                if x >= self.cols:
                    continue
                for y, lit in enumerate(column):
                    if lit:
                        frame[self.text_top + y][x] = color


def seconds_into(background, t):
    """Seconds since this background started; keeps counting while it fades into the next one."""
    return (t - BACKGROUNDS.index(background) * BACKGROUND_INTERVAL) % (len(BACKGROUNDS) * BACKGROUND_INTERVAL)


def blend(old, new, k):
    """Smoothly mix two frames, k from 0 (old) to 1 (new)."""
    k = k * k * (3 - 2 * k)  # smoothstep
    return [[tuple(int(a + (b - a) * k) for a, b in zip(po, pn)) for po, pn in zip(ro, rn)]
            for ro, rn in zip(old, new)]


def time_unready(background, t):
    """Seconds since this background had nothing to show, or None if it is fine.

    Only backgrounds with a ready() function, such as the camera, can be unready, and broken ones. After
    that it stays skipped until its next turn, so a shaky connection doesn't switch back and forth.
    """
    turn = round(t - seconds_into(background, t))
    if SKIPPED.get(background, (None, 0))[0] != turn:
        if background.ready is None or background.ready():
            return None
        SKIPPED[background] = turn, t
    since = SKIPPED[background][1]
    return math.inf if since - turn < 1 else max(0.0, t - since)  # not there from the start: no fade


def report_broken(background, t):
    """Log the current exception and skip the background until its next turn."""
    SKIPPED[background] = round(t - seconds_into(background, t)), -math.inf
    print(f"Background {background.background_name} failed, skipped for this turn:\n{traceback.format_exc()}", flush=True)


def scene(d, t):
    """Current background with its text; switches every BACKGROUND_INTERVAL with a crossfade."""
    levels = d.column_levels(t)

    def draw(background, into):
        frame = background(d, t, levels, into)
        if background.show_text:
            d.draw_text(frame, t)
        return frame

    def with_text(background):
        into = seconds_into(background, t)
        unready = time_unready(background, t)
        old = None
        if unready is None or unready < BACKGROUND_CROSSFADE:
            try:
                old = draw(background, into)
            except Exception:  # whatever is wrong with it, the others still run
                report_broken(background, t)
        if old and unready is None:
            return old
        # Skip it: the next background that needs no check starts early.
        first = BACKGROUNDS.index(background) + 1
        others = [b for b in BACKGROUNDS[first:] + BACKGROUNDS[:first] if b.ready is None]
        for following in others or [background]:
            if following.ready is None and time_unready(following, t) is not None:
                continue  # broken as well
            try:
                new = draw(following, into)
            except Exception:
                report_broken(following, t)
                continue
            return blend(old, new, unready / BACKGROUND_CROSSFADE) if old else new
        return [[(0, 0, 0)] * d.cols for _ in range(d.rows)]

    for background in BACKGROUNDS:  # let it connect shortly before its turn
        if background.ready and seconds_into(background, t) > len(BACKGROUNDS) * BACKGROUND_INTERVAL - READY_AHEAD:
            background.ready()

    current = min(BACKGROUNDS, key=lambda background: seconds_into(background, t))
    into = seconds_into(current, t)
    if into >= BACKGROUND_CROSSFADE or len(BACKGROUNDS) == 1:
        return with_text(current)
    previous = BACKGROUNDS[BACKGROUNDS.index(current) - 1]
    return blend(with_text(previous), with_text(current), into / BACKGROUND_CROSSFADE)


def render(d, t):
    """The scene, or the animation for a sound while the loudspeaker is playing."""
    strength = SPEAKER.strength(t)
    if strength <= 0:
        return scene(d, t)
    sound, began = SPEAKER.shown[2:]
    if (sound, began) in BROKEN_SOUNDS:
        return scene(d, t)
    try:
        waves = sound_frame(d, t, sound, began)
    except Exception:
        BROKEN_SOUNDS.add((sound, began))
        print(f"Animation for {sound} failed:\n{traceback.format_exc()}", flush=True)
        return scene(d, t)
    return blend(scene(d, t), waves, strength) if strength < 1 else waves


def sound_frame(d, t, sound, began):
    """The animation for a sound that began at `began`."""
    name = speaker.background_for(sound)
    background = next((b for b in BACKGROUNDS if b.background_name == name), None)
    if background:
        return background(d, t, d.column_levels(t), max(0.0, t - began))
    return d.speaker_screen.render(t, sound, began)


def send_frame(sock, d, frame):
    """frame: list of rows, each a list of (r, g, b) tuples of 0-255 ints."""
    data = bytearray()
    for row in frame:
        for r, g, b in row:
            try:
                data += bytes((r, g, b))
            except (TypeError, ValueError):  # an animation went a little over 255 or forgot int()
                data += bytes(max(0, min(255, int(c))) for c in (r, g, b))
    sock.sendto(data, d.addr)


def parse_args():
    parser = argparse.ArgumentParser(description='Stream "Luxeria" animations to the LED displays over UDP.')
    parser.add_argument("--host", help="send all frames here instead of to the displays, "
                                       "e.g. 127.0.0.1 for emulator.py")
    parser.add_argument("--background", help="show only this one, named as in the list printed at start")
    parser.add_argument("--sound", help="act as if this clip (or live, message, @fahrplan) plays, over and over")
    args = parser.parse_args()
    if (args.background or args.sound) and not args.host:
        parser.error("--background and --sound are for testing, so they need --host")
    if args.background and args.background not in [b.background_name for b in BACKGROUNDS]:
        parser.error(f"there is no background {args.background!r}, or it could not be loaded (see above)")
    return args


def main():
    args = parse_args()
    displays = [Display(**{**cfg, "host": args.host or cfg["host"]}) for cfg in DISPLAYS]
    if args.background:
        BACKGROUNDS[:] = [b for b in BACKGROUNDS if b.background_name == args.background]
    test_sound = args.sound and speaker.sound_named(args.sound)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    # Frames sit on a fixed 1/MAX_FPS grid of wall-clock time, so animations step evenly
    # and all displays (and restarts) share the same schedule.
    frame_no = math.ceil((time.time() - EPOCH) * MAX_FPS)
    if speaker.SPEAKER_ENABLED and not args.background and not test_sound:
        SPEAKER.start()
    last_error = {}  # display name -> time of the last logged send error
    try:
        while True:
            t = frame_no / MAX_FPS  # shared by all displays, so they switch backgrounds together
            if test_sound and t >= SPEAKER.shown[1]:  # start it (again)
                shortest, longest = speaker.show_times(test_sound)
                # Stories repeat when they are over, everything else runs as long as it may.
                SPEAKER.shown = t, t + (shortest if shortest > speaker.SPEAKER_MIN else longest), test_sound, t
            for d in displays:
                try:
                    send_frame(sock, d, render(d, t))
                except Exception as e:  # e.g. one display unreachable; keep driving the others
                    if t - last_error.get(d.name, -1e9) > 60:
                        print(f"{d.name}: {e!r}", flush=True)
                        last_error[d.name] = t
            frame_no += 1
            delay = frame_no / MAX_FPS - (time.time() - EPOCH)
            if 0 < delay < 1:
                time.sleep(delay)
            elif delay >= 1 or delay < -1.0 / MAX_FPS:
                # More than a frame behind: skip ahead rather than bursting to catch up.
                # Far ahead: the clock was set back, so don't wait for the old time to come round again.
                frame_no = math.ceil((time.time() - EPOCH) * MAX_FPS)
    except KeyboardInterrupt:
        pass
    finally:
        sock.close()


if __name__ == "__main__":
    main()
