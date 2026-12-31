"""The long-awaited Wi-Fi cable: no signal until someone plugs it in. Shown while that clip plays.

On the round display the cable runs all the way around, and the data lights up the Wi-Fi symbols it passes.
"""
import math

from luxeria.gfx import mix, scatter
from luxeria.timetable import write

WLAN_SECONDS = 8.0       # length of the story, which then starts again
PLUG_COMES, PLUG_IN = 1.4, 3.0  # seconds: the plug appears, and clicks into place

NIGHT, WHITE = (6, 8, 26), (240, 240, 240)
OFF, ON, WAVE = (52, 54, 66), (0, 190, 120), (120, 255, 210)
NO, SEARCHING = (255, 30, 20), (120, 122, 140)
CABLE, CABLE_SHADE, DATA = (235, 170, 0), (130, 85, 0), (120, 240, 255)
PLUG = ["..GGGGG",
        "PPGGGGG",
        "PPGGGGG",
        "PPGGGGG",
        "..GGGGG"]
PLUG_COLORS = {"P": (255, 205, 60), "G": (165, 175, 190)}
ROUTER_X, ROUTER_Y = 13, 18  # middle of the router
ARCS = (5, 9, 13)
SMALL = [".#####.",
         "#.....#",
         "..###..",
         ".#...#.",
         "...#...",
         "...#..."]


class WlanCableScreen:
    def __init__(self, rows, cols, ring):
        self.rows, self.cols, self.ring = rows, cols, ring

    def render(self, t, into):
        """Frame at `into` seconds after the clip began."""
        frame = [[NIGHT] * self.cols for _ in range(self.rows)]

        def put(x, y, color):
            if self.ring:
                x %= self.cols
            if 0 <= x < self.cols and 0 <= y < self.rows:
                frame[y][x] = tuple(int(c) for c in color)

        if self.ring:
            self.round_trip(put, into)
        else:
            self.story(put, into % WLAN_SECONDS)
        return frame

    def story(self, put, now):
        online = now - PLUG_IN  # seconds since the click, negative before
        # Wi-Fi symbol: three arcs above the router
        for y in range(ROUTER_Y - 2):
            for x in range(ROUTER_X - 11, ROUTER_X + 12):
                dx, dy = x - ROUTER_X, ROUTER_Y - 3 - y
                if dy < abs(dx) * 0.9:
                    continue
                for number, radius in enumerate(ARCS):
                    if abs(math.hypot(dx, dy) - radius) > 0.9:
                        continue
                    if online < 0:  # one arc after the other, looking for a signal
                        color = SEARCHING if int(now * 4) % 4 == number else OFF
                    elif online < 0.25 * (number + 1):
                        color = OFF
                    else:
                        color = mix(ON, WAVE, max(0.0, math.sin(online * 7 - number * 1.3)))
                    put(x, y, color)
        # router with a light
        for y in range(-2, 3):
            for x in range(-3, 4):
                put(ROUTER_X + x, ROUTER_Y + y, (88, 92, 110))
        put(ROUTER_X - 1, ROUTER_Y, (0, 255, 80) if online >= 0 else NO if now % 0.6 < 0.3 else OFF)
        if online < 0:
            for i in range(5):  # red cross
                put(ROUTER_X + 7 + i, 10 + i, NO)
                put(ROUTER_X + 11 - i, 10 + i, NO)
        write(put, 27, 2, "WLAN!" if online >= 0 else "WLAN?", WAVE if online >= 0 else WHITE)

        # plug and cable come in from the right
        if now >= PLUG_COMES:
            k = min(1.0, (now - PLUG_COMES) / (PLUG_IN - PLUG_COMES))
            away = 32 * (1 - k * k * (3 - 2 * k))
            left = ROUTER_X + 2 + round(away)  # its contacts end up inside the router
            for x in range(left + 7, 48):
                slack = min(1.0, (x - left - 7) / 8)
                y = ROUTER_Y + round(slack * 1.7 * math.sin(x * 0.42 + (now * 5 if online < 0 else PLUG_IN * 5)))
                pulse = online > 0.3 and (x + math.floor(online * 24)) % 9 < 2  # data runs to the router
                put(x, y, DATA if pulse else CABLE)
                put(x, y + 1, CABLE_SHADE)
            for y, line in enumerate(PLUG):
                for x, c in enumerate(line):
                    if c != "." and left + x > ROUTER_X + 3:
                        put(left + x, ROUTER_Y - 2 + y, PLUG_COLORS[c])
        if 0 <= online < 0.6:  # sparks
            for i in range(14):
                angle, speed = 2 * math.pi * scatter(i, 1, 3), 8 + 16 * scatter(i, 2, 3)
                put(ROUTER_X + 4 + round(math.cos(angle) * speed * online), ROUTER_Y + round(math.sin(angle) * speed * online),
                    mix((255, 255, 200), (255, 120, 0), online / 0.6))

    def round_trip(self, put, into):
        cols, symbols, packets = self.cols, 4, 3
        run = math.floor(into * 24)  # even steps
        for x in range(cols):
            y = 7 if abs((x + cols / symbols / 2) % (cols / symbols) - cols / symbols / 2) < 7 else 8  # sags in between
            behind = (run - x) % (cols / packets)
            put(x, y, mix(DATA, CABLE, min(1.0, behind / 7)))
        for number in range(symbols):
            middle = round(number * cols / symbols)
            since = ((run - middle) % (cols / packets)) / 24  # seconds since the last data came past
            for y, line in enumerate(SMALL):
                lit = max(0.0, 1 - abs(since - 0.08 * (len(SMALL) - y)) / 0.45)  # spreads from bottom to top
                for x, c in enumerate(line):
                    if c == "#":
                        put(middle - 3 + x, 1 + y, mix(OFF, WAVE, lit))
