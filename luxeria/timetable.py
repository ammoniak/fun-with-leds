"""Timetable: a split-flap departure board, then a train leaving the station. Shown while a "Fahrplan" plays.

The destinations are made up and the times are simply the next few minutes, so please don't wait for the train.
"""
import math

from luxeria.gfx import scatter

BOARD_SECONDS, TRAIN_SECONDS = 8.0, 7.5   # flat display: how long each of the two is shown, in turns
BOARD_NEXT = 4.5         # seconds until the first train leaves the board and the others move up
FLAP_SECONDS = 0.9       # how long the letters rattle before they stop
CLOCK_OFFSET = 3600      # local time (CET) minus UTC
STATION = "LUXERIA"
DESTINATIONS = ["HAMBURG", "LUZERN", "ZUERICH", "CHAOS", "BERN", "BASEL", "MARS", "LUGANO", "CHUR", "GENF"]  # up to 7 letters

BLUE, DARK_BLUE, WHITE, YELLOW, RED = (10, 24, 120), (5, 12, 66), (235, 235, 235), (255, 205, 40), (215, 0, 12)
NIGHT, PLATFORM, EDGE, RAIL = (4, 6, 24), (46, 46, 52), (190, 190, 180), (95, 80, 70)
ROOF, BODY, GLASS, LIT, WHEEL = (95, 95, 100), (200, 200, 200), (18, 22, 40), (255, 190, 80), (40, 40, 44)

LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789:.?! ", (rows.split() for rows in """
.#. #.# ### #.# #.#|##. #.# ##. #.# ##.|.## #.. #.. #.. .##|##. #.# #.# #.# ##.|### #.. ##. #.. ###|### #.. ##. #.. #..
.## #.. #.# #.# .##|#.# #.# ### #.# #.#|### .#. .#. .#. ###|..# ..# ..# #.# .#.|#.# #.# ##. #.# #.#|#.. #.. #.. #.. ###
#.# ### ### #.# #.#|##. #.# #.# #.# #.#|### #.# #.# #.# ###|##. #.# ##. #.. #..|.#. #.# #.# ### .##|##. #.# ##. #.# #.#
.## #.. .#. ..# ##.|### .#. .#. .#. .#.|#.# #.# #.# #.# ###|#.# #.# #.# #.# .#.|#.# #.# ### ### #.#|#.# #.# .#. #.# #.#
#.# #.# .#. .#. .#.|### ..# .#. #.. ###|### #.# #.# #.# ###|.#. ##. .#. .#. ###|### ..# ### #.. ###|### ..# .## ..# ###
#.# #.# ### ..# ..#|### #.. ### ..# ###|### #.. ### #.# ###|### ..# ..# .#. .#.|### #.# ### #.# ###|### #.# ### ..# ###
. # . # .|. . . . #|##. ..# .#. ... .#.|.#. .#. .#. ... .#.|... ... ... ... ...
""".strip().replace("\n", "|").split("|"))))
FLAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def departure(number, t):
    """(time, destination) of the number-th train."""
    minute = int((t + CLOCK_OFFSET) // 60) + 2 + 3 * number
    return f"{minute // 60 % 24:02}:{minute % 60:02}", DESTINATIONS[number % len(DESTINATIONS)]


def flap(text, width, since, row, t):
    """The text padded to `width` letters, some still rattling `since` seconds after it changed."""
    out = ""
    for i, letter in enumerate(text.ljust(width)):
        if letter not in ":." and since < 0.15 + (FLAP_SECONDS - 0.15) * (i + 1) / width:
            letter = FLAPS[int(scatter(i, row, math.floor(t * 12)) * len(FLAPS))]
        out += letter
    return out


def write(put, x, y, text, color):
    """Draw the text and return the column after it."""
    for letter in text:
        glyph = LETTERS[letter]
        for dy, line in enumerate(glyph):
            for dx, c in enumerate(line):
                if c == "#":
                    put(x + dx, y + dy, color)
        x += len(glyph[0]) + 1
    return x


class Train:
    """A red engine and white coaches driving to the left."""

    def __init__(self, height, engine, coach, coaches):
        self.height, self.engine, self.coach = height, engine, coach
        self.length = engine + coaches * (coach + 1)

    def pixel(self, u, v):
        """Color `u` columns behind the nose and `v` rows below the roof, None beside the train."""
        last = self.height - 1  # the wheels
        if u < self.engine:
            if u < max(0, 3 - v) or (v == last and u % 5 not in (1, 2)):
                return None
            if v == last:
                return WHEEL
            if v == 0:
                return ROOF
            if v == last - 2 and u < 2:
                return YELLOW  # headlight
            if 2 <= u <= 4 and 1 <= v <= last // 2 - 1:
                return GLASS
            middle, center = last // 2, self.engine // 2 + 2  # white cross
            if (v == middle and abs(u - center) <= 1) or (u == center and abs(v - middle) <= 1):
                return WHITE
            return RED
        u -= self.engine
        number, u = divmod(u, self.coach + 1)
        if u == 0:
            return WHEEL if v == last - 1 else None  # coupling
        if v == last:
            return WHEEL if u % (self.coach - 5) in (2, 3) else None
        if v == 0:
            return ROOF
        if u in (2, 3, self.coach - 2, self.coach - 1) and v >= 2:
            return RED  # doors
        if self.length - self.engine - 1 == number * (self.coach + 1) + u and v == last - 2:
            return (255, 0, 0)  # tail light
        if 2 <= v <= last // 2 and 4 < u < self.coach - 3:
            return GLASS if (u - 5) % 4 == 3 else LIT
        return BODY


class TimetableScreen:
    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring
        self.train = Train(7, 13, 16, 2) if ring else Train(10, 18, 22, 3)

    def render(self, t, into):
        """Frame at `into` seconds after the sound began; t gives the time of day."""
        if self.ring:
            return self.round_trip(t, into)
        phase = into % (BOARD_SECONDS + TRAIN_SECONDS)
        number = int(into // (BOARD_SECONDS + TRAIN_SECONDS))
        return self.board(t, phase, number) if phase < BOARD_SECONDS else self.station(t, phase - BOARD_SECONDS)

    def canvas(self, color):
        frame = [[color] * self.cols for _ in range(self.rows)]

        def put(x, y, pixel):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = pixel
        return frame, put

    def board(self, t, phase, number):
        """Three departures in split-flap letters."""
        frame, put = self.canvas(BLUE)
        moved = phase >= BOARD_NEXT
        since = phase - BOARD_NEXT if moved else phase
        for row in range(3):
            top = 8 * row
            if row % 2:
                for y in range(top, top + 8):
                    frame[y] = [DARK_BLUE] * self.cols
            time, name = departure(3 * number + row + moved, t - phase)
            late = since - 0.15 * row  # one row after the other
            write(put, 1, top + 1, flap(time, 5, late, row, t), YELLOW)
            write(put, 20, top + 1, flap(name, 7, late, row + 5, t), WHITE)
        return frame

    def draw_train(self, put, nose, top):
        for u in range(self.train.length):
            if self.ring or 0 <= nose + u < self.cols:
                for v in range(self.train.height):
                    color = self.train.pixel(u, v)
                    if color:
                        put(nose + u, top + v, color)

    def station(self, t, phase):
        """The train waits at the platform and pulls out to the left."""
        frame, put = self.canvas(NIGHT)
        for x in range(self.cols):
            put(x, 20, RAIL)
            put(x, 21, EDGE)
            put(x, 22, PLATFORM)
            put(x, 23, PLATFORM)
        for y in range(1, 8):
            for x in range(1, 4 * len(STATION) + 2):
                put(x, y, BLUE)
        write(put, 2, 2, STATION, WHITE)
        self.clock(put, 42, 4, t)
        moving = max(0.0, phase - 1.0)
        self.draw_train(put, 3 - round(4.2 * moving * moving), 10)
        return frame

    @staticmethod
    def clock(put, cx, cy, t):
        """Station clock with a red second hand."""
        for y in range(-4, 5):
            for x in range(-4, 5):
                if math.hypot(x, y) <= 4.3:
                    put(cx + x, cy + y, WHITE)
        seconds = (t + CLOCK_OFFSET) % 43200
        for turn, length, color in ((seconds / 43200, 2, (0, 0, 0)), (seconds / 3600 % 1, 3, (0, 0, 0)),
                                    (math.floor(seconds) / 60 % 1, 3, (230, 0, 0))):
            for step in range(2 * length + 1):
                put(cx + round(step / 2 * math.sin(2 * math.pi * turn)),
                    cy - round(step / 2 * math.cos(2 * math.pi * turn)), color)

    def round_trip(self, t, into):
        """Round display: the train drives around it and pulls the next departure along."""
        frame, put = self.canvas(NIGHT)
        for x in range(self.cols):
            put(x, 8, RAIL)
        moving = max(0.0, into - 1.0)
        # speeds up for 3 s, then stays at 24 pixels per second
        way = 4 * moving * moving if moving < 3 else 36 + 24 * (moving - 3)
        nose = self.cols // 4 - math.floor(way)
        self.draw_train(put, nose, 1)
        number, since = divmod(into, 6.0)
        time, name = departure(int(number), t - into)
        x = nose + self.train.length + 4
        x = write(put, x, 2, flap(time, 5, since, 0, t), YELLOW)
        write(put, x + 2, 2, flap(name, 5 if len(name) < 6 else 7, since, 5, t), WHITE)
        return frame
