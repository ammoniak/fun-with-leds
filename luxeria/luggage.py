"""An unattended suitcase that gets bored and runs away. Shown while the luggage announcement plays.

On the round display suitcases ride around on a baggage carousel.
"""
import math

from luxeria.timetable import EDGE, NIGHT, PLATFORM, RAIL, YELLOW, write

LUGGAGE_SECONDS = 8.0    # length of the story, which then starts again
WALK_AWAY = 2.2          # seconds: the owner is gone, ...
EYES_OPEN = 2.6          # ... the suitcase wakes up ...
STAND_UP = 5.0           # ... and gets on its legs

# H handle, B case, D straps, L lock, 1 and 2 stickers
SUITCASE = ["....HHHHH....",
            "....H...H....",
            ".BBBBBBBBBBB.",
            "BBDBBBBBBBDBB",
            "BBDBBBBBBBDBB",
            "BBDBBBBBBBDBB",
            "BBDBBBLBBBDBB",
            "B1DBBBBBBBD2B",
            "11DBBBBBBBD22",
            ".BBBBBBBBBBB."]
SUITCASE_COLORS = {"H": (90, 60, 35), "B": (190, 95, 25), "D": (95, 42, 10), "L": (255, 210, 60),
                   "1": (230, 0, 40), "2": (0, 150, 220)}
OWNER = [["..HHH..",
          "..HSS..",
          "..SSS..",
          "..CCC..",
          ".CCCCC.",
          ".CCCCC.",
          "S.CCC.S",
          "..CCC..",
          "..CCC..",
          "..T.T..",
          ".TT..T.",
          ".T...TT",
          "KK...KK"],
         ["..HHH..",
          "..HSS..",
          "..SSS..",
          "..CCC..",
          "..CCC..",
          ".CCCCC.",
          ".SCCCS.",
          "..CCC..",
          "..CCC..",
          "...TT..",
          "...TT..",
          "...TT..",
          "...KKK."]]
OWNER_COLORS = {"H": (110, 60, 20), "S": (255, 185, 140), "C": (40, 90, 220), "T": (70, 70, 95), "K": (130, 130, 140)}
SMALL = ["...HHH...",
         "BBBBBBBBB",
         "BDBBBBBDB",
         "BDBBBBBDB",
         "BDBBBBBDB",
         "BBBBBBBBB"]
SMALL_COLORS = [(190, 95, 25), (200, 0, 60), (0, 130, 170), (110, 50, 200), (60, 140, 30)]
WHITE, BLACK, BELT, BELT_MARK = (255, 255, 255), (0, 0, 0), (38, 38, 44), (120, 120, 128)


class LuggageScreen:
    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the announcement began."""
        frame = [[NIGHT] * self.cols for _ in range(self.rows)]

        def put(x, y, color):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = color

        if self.ring:
            self.carousel(put, into)
        else:
            self.story(put, into % LUGGAGE_SECONDS)
        return frame

    def story(self, put, now):
        for x in range(self.cols):
            for y, color in ((20, EDGE), (21, PLATFORM), (22, PLATFORM), (23, RAIL)):
                put(x, y, color)
        if now % 1.2 < 0.8:
            write(put, 11, 1, "ACHTUNG", YELLOW)

        left, top = 18, 10
        if now >= STAND_UP:  # wiggles up onto its legs, then runs off to the right
            running = max(0.0, now - STAND_UP - 0.6)
            left += round(7 * running + 11 * running * running)
            step = int(now * 9) % 2
            top -= 3 if running and step else 2
            for leg in (3, 8):
                stride = (1 if step else -1) * (1 if leg == 3 else -1) if running else 0
                for y in range(top + 10, 20):
                    put(left + leg + (stride if y > top + 10 else 0), y, SUITCASE_COLORS["H"])
                put(left + leg + stride, 19, WHITE)
                put(left + leg + stride + 1, 19, WHITE)
        for y, line in enumerate(SUITCASE):
            for x, c in enumerate(line):
                if c != ".":
                    put(left + x, top + y, SUITCASE_COLORS[c])

        if now >= EYES_OPEN:
            blink = 0 <= now - EYES_OPEN < 0.15 or 0 <= now - 4.3 < 0.15
            # looks after the owner, to the other side, then at us, and in the end where it is going
            look = 0 if now < 3.4 else 2 if now < 4.3 else 1 if now < STAND_UP else 2
            for eye in (3, 7):
                for x in range(3):
                    for y in range(3):
                        if not blink or y == 2:
                            pupil = x == look and y == 1
                            put(left + eye + x, top + 3 + y, BLACK if pupil or blink else WHITE)
            if 3.4 <= now < STAND_UP:
                write(put, left + 15, top - 2, "?", WHITE)

        # the owner strolls off to the left
        owner = 9 - round(max(0.0, now - 0.5) * 11)
        if now < WALK_AWAY:
            picture = OWNER[int(now * 5) % 2] if now > 0.5 else OWNER[1]
            for y, line in enumerate(picture):
                for x, c in enumerate(line[::-1]):
                    if c != ".":
                        put(owner + x, 7 + y, OWNER_COLORS[c])

    def carousel(self, put, into):
        shift = math.floor(into * 12)  # pixels; even steps
        for x in range(self.cols):
            put(x + shift, 7, BELT_MARK if x % 5 == 0 else BELT)
            put(x, 8, RAIL)
        for number, color in enumerate(SMALL_COLORS):
            left = shift + number * self.cols // len(SMALL_COLORS)
            colors = {"B": color, "D": tuple(c // 3 for c in color), "H": (120, 120, 125)}
            for y, line in enumerate(SMALL):
                for x, c in enumerate(line):
                    if c != ".":
                        put(left + x, 1 + y, colors[c])
            if number % 2 == 0:  # every other one is awake and looks around
                look = int(into * 0.8 + number) % 2
                shut = (into + 0.7 * number) % 2.6 < 0.15
                for eye in (2, 5):
                    for x in range(2):
                        for y in (3, 4):
                            dark = shut or (x == look and y == 4)
                            put(left + eye + x, y, BLACK if dark else WHITE)
