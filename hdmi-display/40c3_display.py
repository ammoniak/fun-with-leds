#!/usr/bin/env python3
"""
40C3 ("Model Citizens") HDMI Framebuffer Display for Raspberry Pi OS Lite (/dev/fb0).
Shows blinking "TAKE OFF PHONE FOR ANIMATION" in idle mode, and switches automatically
to "YOU GOT RICKROLLED" whenever the Rickroll clip/video is triggered via pushbutton
or phone call.
"""

import argparse
import fcntl
import http.client
import json
import math
import mmap
import os
import re
import signal
import struct
import threading
import time
import urllib.parse

# --- Official 40C3 "Model Citizens" Palette (R, G, B) ---
BG_DARK     = (3, 14, 3)
BG_CARD_ON  = (36, 8, 24)
BG_CARD_OFF = (6, 18, 8)
BG_RICK     = (16, 4, 20)
BG_RICK_ON  = (48, 10, 34)
BG_RICK_ALT = (28, 12, 42)
SHADOW_DARK = (8, 2, 12)
NEUTRAL     = (223, 238, 213)
GREEN       = (117, 215, 75)
TEAL        = (19, 210, 195)
PERIWINKLE  = (153, 159, 205)
LAVENDER    = (183, 143, 191)
HOT_PINK    = (245, 85, 158)
ORANGE      = (245, 135, 45)
AMBER       = (255, 190, 55)

PALETTE = [GREEN, TEAL, PERIWINKLE, LAVENDER, HOT_PINK, ORANGE, AMBER]

RICKROLL_BPM = 113.46
RICKROLL_BPS = RICKROLL_BPM / 60.0
RICKROLL_RE = re.compile(r"rick.?roll", re.IGNORECASE)

# Pixel-art dancing Rick Astley (15x17, two poses; mirrored on beats 3 & 4)
RICK_COLORS = {
    "H": (210, 88, 28),    # ginger hair
    "h": (245, 135, 45),   # hair highlight
    "S": (255, 196, 150),  # skin
    "G": (18, 16, 28),     # shades / dark shirt
    "M": (245, 85, 158),   # happy singing mouth
    "C": (238, 212, 162),  # iconic trenchcoat
    "c": (198, 170, 122),  # coat lapel/shading
    "T": (19, 210, 195),   # teal collar stripe
    "P": (38, 44, 68),     # trousers
    "W": (235, 242, 235),  # white sneakers
}

RICK_POSES = [
    [
        "....hHHHHh.....",
        "...hHHHHHHh....",
        "...HHHHHHHH....",
        "...HSSSSSSH....",
        "...SGGGGGGS....",
        "...SSSSSSSS....",
        "....SSMMSS.....",
        ".....SSSS......",
        "..CCcTTTTcCC...",
        ".CCCcGGGGcCCC..",
        "S.CCcGGGGcCC.S.",
        "S..CcGGGGcC..S.",
        "...CCCCCCCC....",
        "....PPPPPP.....",
        "....PP..PP.....",
        "...PP....PP....",
        "..WWW....WWW...",
    ],
    [
        ".....hHHHHh....",
        "....hHHHHHHh...",
        "....HHHHHHHH...",
        "....HSSSSSSH...",
        "....SGGGGGGS...",
        "....SSSSSSSS...",
        ".....SSMMSS....",
        "......SSSS.....",
        ".S.CCcTTTTcCC..",
        "..CCCcGGGGcCCC.",
        "...CCcGGGGcCC.S",
        "...CcGGGGcC..S.",
        "...CCCCCCCC....",
        "....PPPPPP.....",
        "...PP...PP.....",
        "..PP.....PP....",
        ".WWW.....WWW...",
    ],
]
RICK_MOVES = [(0, 1), (1, 1), (0, -1), (1, -1)]

NOTE_GLYPH = [
    "..#####",
    "..#...#",
    "..#...#",
    "..#...#",
    "###.###",
    "###.###",
    ".#...#.",
]

# --- Chunky 7x10 40C3 logo glyphs ---
GLYPHS_40C3 = {
    "4": [
        "....###",
        "...####",
        "..##.##",
        ".##..##",
        "##...##",
        "#######",
        "#######",
        ".....##",
        ".....##",
        ".....##",
    ],
    "0": [
        ".#####.",
        "#######",
        "##...##",
        "##..###",
        "##.#.##",
        "###..##",
        "##...##",
        "##...##",
        "#######",
        ".#####.",
    ],
    "C": [
        ".#####.",
        "#######",
        "##...##",
        "##.....",
        "##.....",
        "##.....",
        "##.....",
        "##...##",
        "#######",
        ".#####.",
    ],
    "3": [
        ".#####.",
        "#######",
        "##...##",
        ".....##",
        "..####.",
        "..####.",
        ".....##",
        "##...##",
        "#######",
        ".#####.",
    ],
}

# --- Complete bold 5x7 pixel bitmap font (A-Z, 0-9, punctuation; zero external deps) ---
FONT_5X7 = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["#...#", "#...#", "#...#", "#####", "....#", "....#", "....#"],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "####.", "#...#", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", "..#..", "..#.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "*": [".....", "..#..", ".###.", "..#..", ".....", ".....", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def blend(c1, c2, t):
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def scale_col(c, f):
    return (
        min(255, max(0, int(c[0] * f))),
        min(255, max(0, int(c[1] * f))),
        min(255, max(0, int(c[2] * f))),
    )


def _proc_playing_state():
    """Inspect local Linux /proc for running aplay clip processes.

    Returns ("rickroll", True) if aplay is playing rickroll,
    ("other", True) if aplay is playing another clip, or (None, False) if idle/unavailable.
     Works even if guest HTTP access on intercom is disabled or tokens rotate.
    """
    if not os.path.isdir("/proc"):
        return None, False
    found_other = False
    try:
        entries = os.listdir("/proc")
    except OSError:
        return None, False
    for entry in entries:
        if not entry.isdigit():
            continue
        try:
            with open(f"/proc/{entry}/cmdline", "rb") as f:
                raw = f.read(4096)
        except OSError:
            continue
        if not raw:
            continue
        parts = [p.decode("utf-8", "replace") for p in raw.split(b"\x00") if p]
        if not parts:
            continue
        exe = os.path.basename(parts[0])
        if exe != "aplay":
            continue
        joined = " ".join(parts[1:])
        if RICKROLL_RE.search(joined):
            return "rickroll", True
        if ".wav" in joined.lower():
            found_other = True
    if found_other:
        return "other", True
    return None, False


class RickrollDetector:
    """Watches the local Pi intercom (both /proc aplay and localhost HTTP status) for Rickroll."""

    POLL_S = 0.35
    MIN_SHOW_S = 4.0
    HOLD_S = 0.8
    MAX_SHOW_S = 120.0

    def __init__(self, api_url="", api_token="", api_token_file=""):
        self.api_url = api_url or "http://127.0.0.1:8080/"
        self.api_token = api_token.strip()
        self.api_token_file = api_token_file
        self._active = False
        self._since = -1e9
        self._until = -1e9
        self._stop = False

    def start(self):
        t = threading.Thread(target=self._run, daemon=True)
        t.start()

    def stop(self):
        self._stop = True

    @property
    def active(self):
        return self._active

    def _read_token(self):
        if self.api_token:
            return self.api_token
        if self.api_token_file:
            try:
                with open(self.api_token_file, "r", encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                return ""
        return ""

    def _api_playing_state(self, conn_box):
        """Query intercom HTTP status; returns ('rickroll'|'other'|None, ok)."""
        parsed = urllib.parse.urlsplit(self.api_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        path = parsed.path or "/"
        token = self._read_token()
        headers = {"X-Token": token} if token else {}
        info = None
        for _ in range(2):
            conn = conn_box[0]
            try:
                if conn is None:
                    cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
                    conn = cls(host, port, timeout=1.5)
                    conn_box[0] = conn
                conn.request("GET", path, headers=headers)
                resp = conn.getresponse()
                body = resp.read()
                if resp.status != 200:
                    return None, False
                info = json.loads(body)
                break
            except Exception:
                if conn_box[0] is not None:
                    try:
                        conn_box[0].close()
                    except Exception:
                        pass
                    conn_box[0] = None
        if info is None:
            return None, False

        sound = str(info.get("sound") or "")
        playing = str(info.get("playing") or "")
        if RICKROLL_RE.search(sound) or RICKROLL_RE.search(playing):
            return "rickroll", True
        if info.get("talking") or sound or playing:
            return "other", True
        return None, True

    def _run(self):
        conn_box = [None]
        while not self._stop:
            now = time.monotonic()
            proc_kind, _ = _proc_playing_state()
            api_kind, _ = self._api_playing_state(conn_box)

            is_rick = proc_kind == "rickroll" or api_kind == "rickroll"
            is_other = not is_rick and (proc_kind == "other" or api_kind == "other")

            if is_rick:
                if not self._active:
                    self._since = now
                self._until = min(self._since + self.MAX_SHOW_S, max(self._since + self.MIN_SHOW_S, now + self.HOLD_S))
                self._active = now < self._until
            elif is_other:
                # Another clip or live announcement took over the speaker -> switch back immediately
                self._active = False
                self._until = -1e9
            else:
                if self._active and now >= self._until:
                    self._active = False

            time.sleep(self.POLL_S)


class FastCanvas:
    """Fast packed-pixel software canvas using C-speed bytearray slicing."""

    def __init__(self, width, height, bpp=32, r_off=16, g_off=8, b_off=0):
        self.w = width
        self.h = height
        self.bpp = bpp
        self.Bpp = bpp // 8
        self.r_off = r_off
        self.g_off = g_off
        self.b_off = b_off
        self.stride = width * self.Bpp
        self.buf = bytearray(self.stride * height)
        self._pack_cache = {}
        self._row_cache = {}

    def pack(self, rgb):
        p = self._pack_cache.get(rgb)
        if p is not None:
            return p
        r, g, b = rgb
        if self.bpp == 32:
            val = (
                (r << self.r_off)
                | (g << self.g_off)
                | (b << self.b_off)
                | (0xFF << 24 if max(self.r_off, self.g_off, self.b_off) < 24 else 0)
            )
            p = struct.pack("<I", val & 0xFFFFFFFF)
        elif self.bpp == 16:
            val = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
            p = struct.pack("<H", val)
        else:
            p = bytes((b, g, r)) if self.r_off == 16 else bytes((r, g, b))
        self._pack_cache[rgb] = p
        return p

    def clear(self, rgb):
        px = self.pack(rgb)
        row = px * self.w
        self.buf[:] = row * self.h

    def fill_rect(self, x, y, w, h, rgb):
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.w, int(x + w))
        y1 = min(self.h, int(y + h))
        if x1 <= x0 or y1 <= y0:
            return
        rw = x1 - x0
        key = (rgb, rw)
        row = self._row_cache.get(key)
        if row is None:
            row = self.pack(rgb) * rw
            if len(self._row_cache) < 4096:
                self._row_cache[key] = row
        Bpp = self.Bpp
        stride = self.stride
        buf = self.buf
        rlen = rw * Bpp
        start = y0 * stride + x0 * Bpp
        for _ in range(y0, y1):
            buf[start : start + rlen] = row
            start += stride

    def stroke_rect(self, x, y, w, h, rgb, thick=1):
        self.fill_rect(x, y, w, thick, rgb)
        self.fill_rect(x, y + h - thick, w, thick, rgb)
        self.fill_rect(x, y, thick, h, rgb)
        self.fill_rect(x + w - thick, y, thick, h, rgb)

    def draw_arc_dots(self, cx, cy, r, a_start, a_end, rgb, thick=2, steps=14):
        for i in range(steps + 1):
            a = a_start + (a_end - a_start) * (i / steps)
            px = cx + math.cos(a) * r
            py = cy + math.sin(a) * r
            self.fill_rect(px - thick * 0.5, py - thick * 0.5, thick, thick, rgb)

    def draw_text(self, text, cx, y, scale, rgb, spacing=1, bold=False):
        text = text.upper()
        glyph_w = 5 * scale
        step = glyph_w + spacing * scale
        total_w = len(text) * step - spacing * scale
        ox = int(cx - total_w * 0.5)
        bw = scale + (1 if bold and scale >= 3 else 0)
        for ch in text:
            rows = FONT_5X7.get(ch, FONT_5X7[" "])
            for ry, line in enumerate(rows):
                for rx, bit in enumerate(line):
                    if bit == "#":
                        self.fill_rect(ox + rx * scale, y + ry * scale, bw, scale, rgb)
            ox += step


class Congress40C3Renderer:
    def __init__(self, w, h, bpp=32, r_off=16, g_off=8, b_off=0, fast_blink=False):
        self.w = w
        self.h = h
        self.fast_blink = fast_blink
        self.portrait = h >= w
        self.canvas = FastCanvas(w, h, bpp, r_off, g_off, b_off)
        self.margin = max(6, min(w, h) // 28)
        self.bg_idle = self._build_bg(
            bg_col=BG_DARK,
            accent_col=GREEN,
            tab_accent=TEAL,
            top_tag="[ PART A1 - HAMBURG ]",
            top_col=GREEN,
            motto="MODEL CITIZENS",
            motto_col=NEUTRAL,
        )
        self.bg_rickroll = self._build_bg(
            bg_col=BG_RICK,
            accent_col=HOT_PINK,
            tab_accent=AMBER,
            top_tag="[ * RICKROLL ALERT * ]",
            top_col=AMBER,
            motto="RICK ASTLEY LIVE",
            motto_col=TEAL,
        )

    def _build_bg(self, bg_col, accent_col, tab_accent, top_tag, top_col, motto, motto_col):
        c = self.canvas
        w, h = self.w, self.h
        m = self.margin
        c.clear(bg_col)

        grid_col = blend(bg_col, accent_col, 0.16)
        cross_col = blend(bg_col, NEUTRAL, 0.20)
        step = max(16, min(w, h) // 10)
        for x in range(0, w, step):
            c.fill_rect(x, 0, 1, h, grid_col)
        for y in range(0, h, step):
            c.fill_rect(0, y, w, 1, grid_col)

        for x in range(step, w, step * 2):
            for y in range(step, h, step * 3):
                c.fill_rect(x - 2, y, 5, 1, cross_col)
                c.fill_rect(x, y - 2, 1, 5, cross_col)

        c.stroke_rect(m, m, w - m * 2, h - m * 2, blend(bg_col, accent_col, 0.50), thick=max(1, m // 4))

        clen = max(14, min(w, h) // 12)
        ct = max(2, min(w, h) // 70)
        c.fill_rect(m, m, clen, ct, NEUTRAL)
        c.fill_rect(m, m, ct, clen, NEUTRAL)
        c.fill_rect(w - m - clen, m, clen, ct, NEUTRAL)
        c.fill_rect(w - m - ct, m, ct, clen, NEUTRAL)
        c.fill_rect(m, h - m - ct, clen, ct, NEUTRAL)
        c.fill_rect(m, h - m - clen, ct, clen, NEUTRAL)
        c.fill_rect(w - m - clen, h - m - ct, clen, ct, NEUTRAL)
        c.fill_rect(w - m - ct, h - m - clen, ct, clen, NEUTRAL)

        tab_col = blend(bg_col, tab_accent, 0.72)
        tab_len = max(5, m)
        for frac in (0.25, 0.5, 0.75):
            py = int(m + (h - m * 2) * frac)
            c.fill_rect(m, py, tab_len, ct, tab_col)
            c.fill_rect(w - m - tab_len, py, tab_len, ct, tab_col)

        if self.portrait:
            s_tag = max(1, w // 150)
            c.draw_text(top_tag, w // 2, int(h * 0.032), s_tag, top_col)
            s_motto = max(2, w // 105)
            c.draw_text(motto, w // 2, int(h * 0.195), s_motto, motto_col)
        else:
            left_cx = int(w * 0.19)
            s_motto = max(2, h // 105)
            c.draw_text(motto, left_cx, int(h * 0.66), s_motto, motto_col)

        return bytearray(c.buf)

    def _point_on_frame(self, d):
        m = self.margin
        rw = self.w - m * 2
        rh = self.h - m * 2
        perim = 2 * (rw + rh)
        rem = d % perim
        if rem < rw:
            return m + rem, m
        rem -= rw
        if rem < rh:
            return m + rw, m + rem
        rem -= rh
        if rem < rw:
            return m + rw - rem, m + rh
        rem -= rw
        return m, m + rh - rem

    def _draw_40c3_logo(self, x, y, box_w, box_h, t, party=False):
        c = self.canvas
        chars = ["4", "0", "C", "3"]
        total_cols = 4 * 7 + 3
        px = max(2, min(box_w // total_cols, box_h // 10))
        draw_w = px * total_cols
        draw_h = px * 10
        ox = x + (box_w - draw_w) // 2
        oy = y + (box_h - draw_h) // 2
        if party:
            shift = int(t * RICKROLL_BPS * 2)
            party_ring = [HOT_PINK, AMBER, TEAL, GREEN, ORANGE, LAVENDER]
            cols = [party_ring[(ci + shift) % len(party_ring)] for ci in range(4)]
        else:
            cols = [GREEN, TEAL, HOT_PINK, AMBER]
        gap = 1 if px >= 4 else 0
        speed = 7.5 if party else 3.0

        for ci, ch in enumerate(chars):
            rows = GLYPHS_40C3[ch]
            bx0 = ox + ci * 8 * px
            for ry, line in enumerate(rows):
                for rx, bit in enumerate(line):
                    if bit == "#":
                        wave = math.sin(t * speed - ci * 0.9 - (rx + ry) * 0.25)
                        col = NEUTRAL if wave > 0.82 else cols[ci]
                        c.fill_rect(bx0 + rx * px, oy + ry * px, px - gap, px - gap, col)

    def _draw_color_strip(self, x, y, w, h, t, speed=4.5):
        c = self.canvas
        n = len(PALETTE)
        gap = max(2, w // 55)
        seg_w = (w - gap * (n - 1)) // n
        active = int(abs(t) * speed) % n
        if t < 0:
            active = (n - 1) - active
        for i, col in enumerate(PALETTE):
            sx = x + i * (seg_w + gap)
            hot = i == active
            draw_col = col if hot else scale_col(col, 0.58)
            boost = max(2, h // 3) if hot else 0
            c.fill_rect(sx, y - boost // 2, seg_w, h + boost, draw_col)

    def _draw_phone_icon(self, cx, cy, scale, t, blink_on):
        c = self.canvas
        jx = int(math.sin(t * 34.0) * 2.5 * scale) if blink_on else 0
        cx += jx
        col = AMBER if blink_on else scale_col(GREEN, 0.55)
        bw = int(20 * scale)
        bh = int(34 * scale)
        x0 = cx - bw // 2
        y0 = cy - bh // 2

        c.fill_rect(cx + int(4 * scale), y0 - int(7 * scale), max(2, int(2.5 * scale)), int(8 * scale), col)
        c.fill_rect(x0, y0, bw, bh, BG_CARD_OFF)
        c.stroke_rect(x0, y0, bw, bh, col, thick=max(2, int(2 * scale)))
        scol = GREEN if blink_on else scale_col(TEAL, 0.7)
        c.fill_rect(x0 + int(4 * scale), y0 + int(4 * scale), bw - int(8 * scale), int(10 * scale), scol)
        kcol = NEUTRAL if blink_on else scale_col(NEUTRAL, 0.4)
        ds = max(2, int(2.5 * scale))
        for r in range(3):
            for k in range(3):
                kx = x0 + int((4.5 + k * 4.8) * scale)
                ky = y0 + int((17.5 + r * 4.5) * scale)
                c.fill_rect(kx, ky, ds, ds, kcol)

        wp = (t * 2.6) % 1.0
        for i in range(3):
            p = (wp + i * 0.33) % 1.0
            rad = (15.0 + p * 20.0) * scale
            fade = (1.0 - p) * (1.0 if blink_on else 0.25)
            acol = blend(BG_CARD_ON if blink_on else BG_CARD_OFF, HOT_PINK if i % 2 == 0 else AMBER, fade)
            th = max(2, int(2 * scale))
            c.draw_arc_dots(cx, cy, rad, -0.55, 0.55, acol, thick=th, steps=9)
            c.draw_arc_dots(cx, cy, rad, math.pi - 0.55, math.pi + 0.55, acol, thick=th, steps=9)

    def _draw_note(self, cx, cy, px, col):
        c = self.canvas
        ox = cx - (7 * px) // 2
        oy = cy - (7 * px) // 2
        for ry, row in enumerate(NOTE_GLYPH):
            for rx, bit in enumerate(row):
                if bit == "#":
                    c.fill_rect(ox + rx * px, oy + ry * px, px, px, col)

    def _draw_dancing_rick(self, cx, cy, px, t):
        c = self.canvas
        beat_pos = t * RICKROLL_BPS
        beat_idx = int(beat_pos)
        pose_idx, mirror = RICK_MOVES[beat_idx % len(RICK_MOVES)]
        pose = RICK_POSES[pose_idx]

        bounce = -int(abs(math.sin(beat_pos * math.pi)) * max(2, px))
        sway = int(math.sin(beat_pos * math.pi * 0.5) * px * 1.5)
        rows_n = len(pose)
        cols_n = len(pose[0])
        ox = cx + sway - (cols_n * px) // 2
        oy = cy + bounce - (rows_n * px) // 2

        # Soft spotlight halo behind Rick
        spot_col = blend(BG_RICK_ON, HOT_PINK if beat_idx % 2 == 0 else TEAL, 0.22)
        c.fill_rect(ox - px * 2, oy + rows_n * px - px * 2, (cols_n + 4) * px, px * 2, spot_col)

        for ry, line in enumerate(pose):
            for rx, ch in enumerate(line):
                col = RICK_COLORS.get(ch)
                if col is None:
                    continue
                draw_x = (cols_n - 1 - rx) if mirror < 0 else rx
                c.fill_rect(ox + draw_x * px, oy + ry * px, px, px, col)

        # Bouncing musical notes on both sides
        note_px = max(2, (px * 2) // 3)
        left_y = cy - int(math.sin(beat_pos * math.pi * 1.0) * px * 3.0) - px * 2
        right_y = cy + int(math.sin(beat_pos * math.pi * 1.0) * px * 3.0) - px * 2
        side_dx = (cols_n * px) // 2 + note_px * 5
        self._draw_note(cx - side_dx, left_y, note_px, TEAL if beat_idx % 2 == 0 else AMBER)
        self._draw_note(cx + side_dx, right_y, note_px, HOT_PINK if beat_idx % 2 == 0 else GREEN)

    def _draw_callout_card(self, x, y, w, h, t):
        c = self.canvas
        freq = 2.6 if self.fast_blink else 1.45
        blink_on = ((t * freq) % 1.0) < 0.62

        fill = BG_CARD_ON if blink_on else BG_CARD_OFF
        border = HOT_PINK if blink_on else scale_col(GREEN, 0.42)
        thick = max(3, min(w, h) // 55) if blink_on else max(1, min(w, h) // 110)

        c.fill_rect(x, y, w, h, fill)
        c.stroke_rect(x, y, w, h, border, thick=thick)

        tk_col = AMBER if blink_on else scale_col(TEAL, 0.38)
        ins = max(5, min(w, h) // 32)
        tl = max(8, min(w, h) // 18)
        tt = max(2, thick // 2)
        c.fill_rect(x + ins, y + ins, tl, tt, tk_col)
        c.fill_rect(x + ins, y + ins, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + ins, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + ins, tt, tl, tk_col)
        c.fill_rect(x + ins, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + ins, y + h - ins - tl, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + h - ins - tl, tt, tl, tk_col)

        label_col = NEUTRAL if blink_on else blend(BG_CARD_OFF, GREEN, 0.32)
        sub_col = TEAL if blink_on else blend(BG_CARD_OFF, TEAL, 0.32)
        urg_col = HOT_PINK if blink_on else blend(BG_CARD_OFF, ORANGE, 0.30)
        num_col = AMBER if blink_on else blend(BG_CARD_OFF, HOT_PINK, 0.28)

        if self.portrait:
            sc = max(1.0, w / 195.0)
            self._draw_phone_icon(x + w // 2, y + int(h * 0.15), sc, t, blink_on)

            ls_top = max(2, w // 68)
            ls_hero = max(3, w // 56)
            ls_for = max(2, w // 82)
            ls_anim = max(2, w // 68)

            c.draw_text("TAKE OFF", x + w // 2, y + int(h * 0.31), ls_top, label_col, bold=True)
            c.draw_text("PHONE", x + w // 2, y + int(h * 0.42), ls_hero, num_col, bold=True)

            div_w = int(w * 0.68)
            div_col = HOT_PINK if blink_on else scale_col(TEAL, 0.35)
            c.fill_rect(x + (w - div_w) // 2, y + int(h * 0.56), div_w, max(2, h // 140), div_col)

            c.draw_text("FOR", x + w // 2, y + int(h * 0.62), ls_for, sub_col, bold=True)
            c.draw_text("ANIMATION", x + w // 2, y + int(h * 0.73), ls_anim, urg_col, bold=True)
        else:
            sc = max(1.0, h / 160.0)
            icon_x = x + int(w * 0.13)
            self._draw_phone_icon(icon_x, y + h // 2, sc, t, blink_on)

            text_cx = x + int(w * 0.60)
            text_w = int(w * 0.74)
            ls_hero = max(3, min(text_w // 115, h // 42))
            ls_sub = max(3, min(text_w // 115, h // 46))
            c.draw_text("TAKE OFF PHONE", text_cx, y + int(h * 0.22), ls_hero, num_col, bold=True)
            c.draw_text("FOR ANIMATION", text_cx, y + int(h * 0.56), ls_sub, urg_col, bold=True)

    def _draw_rickroll_card(self, x, y, w, h, t):
        c = self.canvas
        beat_pos = t * RICKROLL_BPS
        beat_idx = int(beat_pos)
        beat_frac = beat_pos - beat_idx
        flash = beat_frac < 0.55

        fill = BG_RICK_ON if beat_idx % 2 == 0 else BG_RICK_ALT
        if flash:
            fill = blend(fill, HOT_PINK if beat_idx % 2 == 0 else AMBER, 0.14)
        border = AMBER if beat_idx % 2 == 0 else HOT_PINK
        thick = max(4, min(w, h) // 48) if flash else max(2, min(w, h) // 75)

        c.fill_rect(x, y, w, h, fill)
        c.stroke_rect(x, y, w, h, border, thick=thick)

        tk_col = TEAL if beat_idx % 2 == 0 else GREEN
        ins = max(5, min(w, h) // 32)
        tl = max(10, min(w, h) // 16)
        tt = max(2, thick // 2)
        c.fill_rect(x + ins, y + ins, tl, tt, tk_col)
        c.fill_rect(x + ins, y + ins, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + ins, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + ins, tt, tl, tk_col)
        c.fill_rect(x + ins, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + ins, y + h - ins - tl, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + h - ins - tl, tt, tl, tk_col)

        you_col = NEUTRAL if flash else AMBER
        rr_col = AMBER if beat_idx % 2 == 0 else HOT_PINK
        sub1_col = TEAL if beat_idx % 2 == 0 else NEUTRAL
        sub2_col = GREEN if beat_idx % 2 == 0 else AMBER

        if self.portrait:
            rick_px = max(3, min(w // 44, h // 72))
            self._draw_dancing_rick(x + w // 2, y + int(h * 0.22), rick_px, t)

            # "YOU GOT" (7 chars -> 41*scale) & "RICKROLLED" (10 chars -> 59*scale)
            ls_you = max(2, min((w - 28) // 42, h // 95))
            ls_rr = max(2, min((w - 28) // 60, h // 112))
            cx = x + w // 2
            y_you = y + int(h * 0.43)
            y_rr = y + int(h * 0.54)

            c.draw_text("YOU GOT", cx + 3, y_you + 3, ls_you, SHADOW_DARK, bold=True)
            c.draw_text("YOU GOT", cx, y_you, ls_you, you_col, bold=True)

            c.draw_text("RICKROLLED", cx + 3, y_rr + 3, ls_rr, SHADOW_DARK, bold=True)
            c.draw_text("RICKROLLED", cx, y_rr, ls_rr, rr_col, bold=True)

            # Segmented neon beat bar
            div_w = int(w * 0.74)
            div_x = x + (w - div_w) // 2
            div_y = y + int(h * 0.65)
            div_h = max(4, h // 110)
            segs = len(PALETTE)
            seg_gap = 3
            seg_w = max(4, (div_w - seg_gap * (segs - 1)) // segs)
            for i in range(segs):
                scol = PALETTE[(i + beat_idx) % segs]
                c.fill_rect(div_x + i * (seg_w + seg_gap), div_y, seg_w, div_h, scol)

            ls_sub = max(2, min((w - 28) // 74, h // 185))
            c.draw_text("NEVER GONNA", cx, y + int(h * 0.71), ls_sub, sub1_col, bold=True)
            c.draw_text("GIVE YOU UP!", cx, y + int(h * 0.79), ls_sub, sub2_col, bold=True)

            ls_tag = max(1, min((w - 28) // 90, h // 260))
            star = "*" if flash else "+"
            c.draw_text(f"{star} HAHA! {star}", cx, y + int(h * 0.89), ls_tag, ORANGE if flash else LAVENDER, bold=True)
        else:
            rick_px = max(3, min(w // 95, h // 26))
            self._draw_dancing_rick(x + int(w * 0.18), y + h // 2, rick_px, t)

            text_cx = x + int(w * 0.63)
            text_w = int(w * 0.66)
            ls_you = max(3, min(text_w // 65, h // 38))
            ls_rr = max(3, min(text_w // 62, h // 36))
            ls_sub = max(2, min(text_w // 145, h // 72))

            c.draw_text("YOU GOT", text_cx + 3, y + int(h * 0.16) + 3, ls_you, SHADOW_DARK, bold=True)
            c.draw_text("YOU GOT", text_cx, y + int(h * 0.16), ls_you, you_col, bold=True)

            c.draw_text("RICKROLLED", text_cx + 3, y + int(h * 0.42) + 3, ls_rr, SHADOW_DARK, bold=True)
            c.draw_text("RICKROLLED", text_cx, y + int(h * 0.42), ls_rr, rr_col, bold=True)

            c.draw_text("NEVER GONNA GIVE YOU UP!", text_cx, y + int(h * 0.74), ls_sub, sub1_col, bold=True)

    def _draw_bottom_bars(self, x, y, w, h, t, rickroll=False):
        c = self.canvas
        bars = 14
        gap = max(2, w // 55)
        bw = max(2, (w - gap * (bars - 1)) // bars)
        bar_area_h = int(h * 0.64)
        seg_h = max(3, bar_area_h // 11)
        seg_gap = max(2, seg_h // 2)
        base_y = y + bar_area_h

        for i in range(bars):
            if rickroll:
                beat_w = t * RICKROLL_BPS * math.pi
                lvl = 0.30 + 0.70 * abs(math.sin(beat_w + i * 0.62) * math.cos(beat_w * 0.5 - i * 0.37))
            else:
                lvl = 0.22 + 0.78 * abs(math.sin(t * 2.6 + i * 0.52) * math.cos(t * 1.15 - i * 0.31))
            bh = max(seg_h, int(bar_area_h * lvl))
            bx = x + i * (bw + gap)
            col = PALETTE[(i + (int(t * 6) if rickroll else 0)) % len(PALETTE)]
            cur = 0
            while cur + seg_h <= bh:
                c.fill_rect(bx, base_y - cur - seg_h, bw, seg_h, col)
                cur += seg_h + seg_gap

        if rickroll:
            dot = "!" if int(t * RICKROLL_BPS * 2) % 2 == 0 else "*"
            fs = max(1, min(w // 150, 2))
            c.draw_text(f"{dot} YOU GOT RICKROLLED {dot}", x + w // 2, y + h - 9 * fs, fs, AMBER)
        else:
            dot = "*" if int(t * 2.5) % 2 == 0 else " "
            fs = max(1, w // 125)
            c.draw_text(f"{dot} LUXERIA - 40C3 {dot}", x + w // 2, y + h - 9 * fs, fs, TEAL)

    def render(self, t, rickroll=False):
        c = self.canvas
        w, h = self.w, self.h
        c.buf[:] = self.bg_rickroll if rickroll else self.bg_idle

        m = self.margin
        perim = 2 * ((w - m * 2) + (h - m * 2))
        runners = [HOT_PINK, AMBER, TEAL, GREEN, ORANGE, LAVENDER] if rickroll else [GREEN, TEAL, HOT_PINK, AMBER]
        r_sz = max(4, min(w, h) // (38 if rickroll else 45))
        r_speed = 340.0 if rickroll else 180.0
        for idx, col in enumerate(runners):
            rx, ry = self._point_on_frame(t * r_speed + (idx / len(runners)) * perim)
            c.fill_rect(rx - r_sz, ry - r_sz, r_sz * 2, r_sz * 2, col)

        pad = max(14, min(w, h) // 13)
        strip_speed = 9.0 if rickroll else 4.5
        if self.portrait:
            inner_w = w - pad * 2
            self._draw_40c3_logo(pad, int(h * 0.068), inner_w, int(h * 0.11), t, party=rickroll)
            self._draw_color_strip(pad + 4, int(h * 0.232), inner_w - 8, max(5, h // 95), t, speed=strip_speed)

            if rickroll:
                card_y = int(h * 0.265)
                card_h = int(h * 0.462)
                self._draw_rickroll_card(pad - 2, card_y, inner_w + 4, card_h, t)
            else:
                card_y = int(h * 0.27)
                card_h = int(h * 0.45)
                self._draw_callout_card(pad - 2, card_y, inner_w + 4, card_h, t)

            self._draw_color_strip(pad + 4, int(h * 0.745), inner_w - 8, max(5, h // 105), -t, speed=strip_speed)
            self._draw_bottom_bars(pad, int(h * 0.785), inner_w, int(h * 0.175), t, rickroll=rickroll)
        else:
            left_w = int(w * 0.34)
            self._draw_40c3_logo(pad, int(h * 0.14), left_w - pad, int(h * 0.44), t, party=rickroll)
            self._draw_color_strip(pad + 4, int(h * 0.80), left_w - pad - 8, max(5, h // 32), t, speed=strip_speed)
            if rickroll:
                self._draw_rickroll_card(left_w + 10, pad + 6, w - left_w - pad - 16, h - (pad + 6) * 2, t)
            else:
                self._draw_callout_card(left_w + 10, pad + 6, w - left_w - pad - 16, h - (pad + 6) * 2, t)

        beam_col = HOT_PINK if rickroll else GREEN
        beam_y = int((t * (200.0 if rickroll else 120.0)) % (h + 40)) - 20
        if 0 <= beam_y < h:
            c.fill_rect(m, beam_y, w - m * 2, max(1, h // 320), blend(BG_RICK if rickroll else BG_DARK, beam_col, 0.28))

        return c.buf


def query_fb_info(fb_dev):
    FBIOGET_VSCREENINFO = 0x4600
    FBIOGET_FSCREENINFO = 0x4602

    fd = os.open(fb_dev, os.O_RDWR)
    try:
        vinfo = bytearray(160)
        finfo = bytearray(68)
        fcntl.ioctl(fd, FBIOGET_VSCREENINFO, vinfo)
        fcntl.ioctl(fd, FBIOGET_FSCREENINFO, finfo)
        xres, yres, vxres, vyres, xoff, yoff, bpp = struct.unpack_from("<7I", vinfo, 0)
        r_off = struct.unpack_from("<I", vinfo, 36)[0]
        g_off = struct.unpack_from("<I", vinfo, 48)[0]
        b_off = struct.unpack_from("<I", vinfo, 60)[0]
        fb_name = os.path.basename(fb_dev)
        stride_path = f"/sys/class/graphics/{fb_name}/stride"
        if os.path.exists(stride_path):
            with open(stride_path) as sf:
                stride = int(sf.read().strip())
        else:
            stride = xres * (bpp // 8)
        return fd, xres, yres, bpp, stride, r_off, g_off, b_off
    except Exception:
        os.close(fd)
        raise


def rotate_buffer(src, sw, sh, Bpp, quarter_turns):
    qt = quarter_turns % 4
    if qt == 0:
        return src, sw, sh
    if qt == 2:
        dst = bytearray(len(src))
        s_stride = sw * Bpp
        for y in range(sh):
            row = src[y * s_stride : (y + 1) * s_stride]
            rev = bytearray(s_stride)
            for x in range(sw):
                rev[(sw - 1 - x) * Bpp : (sw - x) * Bpp] = row[x * Bpp : (x + 1) * Bpp]
            dst[(sh - 1 - y) * s_stride : (sh - y) * s_stride] = rev
        return dst, sw, sh
    dw, dh = sh, sw
    dst = bytearray(dw * dh * Bpp)
    if qt == 1:
        for y in range(sh):
            dx = sh - 1 - y
            src_row = y * sw * Bpp
            for x in range(sw):
                s_idx = src_row + x * Bpp
                d_idx = (x * dw + dx) * Bpp
                dst[d_idx : d_idx + Bpp] = src[s_idx : s_idx + Bpp]
    else:
        for y in range(sh):
            src_row = y * sw * Bpp
            for x in range(sw):
                s_idx = src_row + x * Bpp
                d_idx = ((sw - 1 - x) * dw + y) * Bpp
                dst[d_idx : d_idx + Bpp] = src[s_idx : s_idx + Bpp]
    return dst, dw, dh


def write_ppm(path, buf, w, h):
    with open(path, "wb") as f:
        f.write(f"P6\n{w} {h}\n255\n".encode("ascii"))
        out = bytearray(w * h * 3)
        j = 0
        for i in range(0, len(buf), 4):
            out[j] = buf[i + 2]
            out[j + 1] = buf[i + 1]
            out[j + 2] = buf[i]
            j += 3
        f.write(out)


def set_console_cursor(visible):
    seq = b"\x1b[?25h" if visible else b"\x1b[?25l\x1b[9;0]\x1b[2J\x1b[H"
    for tty in ("/dev/tty1", "/dev/tty0"):
        try:
            with open(tty, "wb", buffering=0) as f:
                f.write(seq)
            return
        except OSError:
            pass


def main():
    ap = argparse.ArgumentParser(description="40C3 HDMI Framebuffer Display")
    ap.add_argument("--fb", default="/dev/fb0", help="Framebuffer device (default: /dev/fb0)")
    ap.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270], help="Rotate image clockwise")
    ap.add_argument("--fps", type=float, default=15.0, help="Target FPS (default: 15)")
    ap.add_argument("--fast", action="store_true", help="Faster blinking rhythm")
    ap.add_argument("--rickroll", action="store_true", help="Force YOU GOT RICKROLLED screen (for testing)")
    ap.add_argument("--api-url", default="http://127.0.0.1:8080/", help="Local intercom status URL")
    ap.add_argument("--api-token", default="", help="Intercom guest/admin token")
    ap.add_argument("--api-token-file", default="", help="File containing intercom token")
    ap.add_argument("--test-ppm", default="", help="Render a preview PPM file instead of writing to /dev/fb0")
    ap.add_argument("--test-size", default="400x1280", help="Preview size WxH for --test-ppm")
    ap.add_argument("--test-time", type=float, default=0.2, help="Timestamp in seconds for --test-ppm")
    args = ap.parse_args()

    if args.test_ppm:
        tw, th = (int(v) for v in args.test_size.lower().split("x"))
        rend = Congress40C3Renderer(tw, th, bpp=32, r_off=16, g_off=8, b_off=0, fast_blink=args.fast)
        buf = rend.render(args.test_time, rickroll=args.rickroll)
        write_ppm(args.test_ppm, buf, tw, th)
        print(f"Wrote preview {tw}x{th} to {args.test_ppm}")
        return

    fd, xres, yres, bpp, stride, r_off, g_off, b_off = query_fb_info(args.fb)
    Bpp = bpp // 8
    fb_size = stride * yres
    print(f"40C3 Display active on {args.fb}: {xres}x{yres} @ {bpp}bpp (stride={stride}, rot={args.rotate}°)", flush=True)

    qt = (args.rotate // 90) % 4
    rw, rh = (yres, xres) if (qt % 2 == 1) else (xres, yres)
    rend = Congress40C3Renderer(rw, rh, bpp=bpp, r_off=r_off, g_off=g_off, b_off=b_off, fast_blink=args.fast)

    detector = RickrollDetector(
        api_url=args.api_url,
        api_token=args.api_token,
        api_token_file=args.api_token_file,
    )
    detector.start()

    running = True

    def handle_stop(signum, frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)

    fb_mem = mmap.mmap(fd, fb_size, mmap.MAP_SHARED, mmap.PROT_WRITE | mmap.PROT_READ)
    set_console_cursor(False)
    frame_interval = 1.0 / max(1.0, args.fps)
    t0 = time.monotonic()
    was_rickroll = False
    rick_t0 = 0.0

    try:
        while running:
            t_frame = time.monotonic()
            t = t_frame - t0
            is_rick = args.rickroll or detector.active
            if is_rick and not was_rickroll:
                rick_t0 = t_frame
                print("Rickroll detected -> showing YOU GOT RICKROLLED", flush=True)
            elif not is_rick and was_rickroll:
                print("Rickroll ended -> back to idle screen", flush=True)
            was_rickroll = is_rick

            buf = rend.render((t_frame - rick_t0) if is_rick else t, rickroll=is_rick)
            if qt != 0:
                buf, _, _ = rotate_buffer(buf, rw, rh, Bpp, qt)

            row_bytes = xres * Bpp
            if stride == row_bytes:
                fb_mem.seek(0)
                fb_mem.write(buf)
            else:
                for y in range(yres):
                    fb_mem.seek(y * stride)
                    fb_mem.write(buf[y * row_bytes : (y + 1) * row_bytes])

            elapsed = time.monotonic() - t_frame
            sleep_for = frame_interval - elapsed
            if sleep_for > 0:
                time.sleep(sleep_for)
    finally:
        detector.stop()
        fb_mem.seek(0)
        fb_mem.write(bytes(fb_size))
        fb_mem.close()
        os.close(fd)
        set_console_cursor(True)
        print("Stopped cleanly.", flush=True)


if __name__ == "__main__":
    main()
