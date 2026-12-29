#!/usr/bin/env python3
"""
40C3 ("Model Citizens") HDMI Framebuffer Display for Raspberry Pi OS Lite (/dev/fb0).
- Idle mode:     40C3 style with blinking "CONNECTED TO DECT / (LUXERIA ANALOG TELEPHONE)"
                 and small footer "* TEL: 5891 - 40C3 *"
- On-call mode:  Bright high-visibility ON-AIR animation "TALK LOUD AND CLEARLY! / MUMBLING ISNT AN OPTION!"
                 automatically triggered when an incoming phone call / live talk is active on intercom.

Token is NOT stored in git; provide via --api-token, DINGDONG_TOKEN env var, or ~/.dingdong_token.
"""

import argparse
import fcntl
import json
import math
import mmap
import os
import signal
import struct
import threading
import time
import urllib.request

# --- Official 40C3 "Model Citizens" Palette (R, G, B) ---
BG_DARK     = (3, 14, 3)
BG_CARD_ON  = (36, 8, 24)
BG_CARD_OFF = (6, 18, 8)
NEUTRAL     = (223, 238, 213)
GREEN       = (117, 215, 75)
TEAL        = (19, 210, 195)
PERIWINKLE  = (153, 159, 205)
LAVENDER    = (183, 143, 191)
HOT_PINK    = (245, 85, 158)
ORANGE      = (245, 135, 45)
AMBER       = (255, 190, 55)

# Bright high-visibility call-active palette (40C3 bright mode)
BRIGHT_BG_A = (242, 252, 230)   # Radiant 40C3 off-white sage
BRIGHT_BG_B = (255, 244, 188)   # Radiant warm amber-white flash
BRIGHT_INK  = (8, 24, 10)       # Deep crisp forest-black ink
BRIGHT_PINK = (218, 28, 112)    # Vivid high-contrast hot pink
BRIGHT_TEAL = (0, 132, 122)     # Deep punchy teal on bright bg
BRIGHT_ORG  = (230, 95, 15)     # Punchy orange
BRIGHT_GRN  = (62, 168, 32)     # Vivid 40C3 green on bright bg
WHITE       = (255, 255, 255)

PALETTE = [GREEN, TEAL, PERIWINKLE, LAVENDER, HOT_PINK, ORANGE, AMBER]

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


def load_token(cli_token, token_file):
    if cli_token:
        return cli_token.strip()
    env_tok = os.environ.get("DINGDONG_TOKEN", "").strip()
    if env_tok:
        return env_tok
    if token_file:
        path = os.path.expanduser(token_file)
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return f.read().strip()
            except OSError:
                pass
    return ""


class CallStatusPoller:
    """Polls local intercom API in a background daemon thread to detect incoming calls."""

    def __init__(self, url, token, interval=0.25):
        self.url = url
        self.token = token
        self.interval = interval
        self.call_active = False
        self.last_ok = 0.0
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if not self.url or not self.token:
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        headers = {"Accept": "application/json", "X-Token": self.token}
        while not self._stop.is_set():
            try:
                req = urllib.request.Request(self.url, headers=headers, method="GET")
                with urllib.request.urlopen(req, timeout=1.5) as resp:
                    data = json.loads(resp.read().decode("utf-8", "replace"))
                phone_obj = data.get("phone")
                phone_calling = isinstance(phone_obj, dict) and bool(phone_obj.get("calling"))
                talking = bool(data.get("talking"))
                sound = data.get("sound")
                active = talking or phone_calling or (sound == "@live")
                if active != self.call_active:
                    print(f"[CallStatus] call_active={active} (talking={talking}, sound={sound})", flush=True)
                self.call_active = active
                self.last_ok = time.monotonic()
            except Exception:
                if time.monotonic() - self.last_ok > 5.0:
                    self.call_active = False
            self._stop.wait(self.interval)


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
        self.bg_idle = self._build_idle_bg()
        self.bg_call_a = self._build_bright_call_bg(BRIGHT_BG_A)
        self.bg_call_b = self._build_bright_call_bg(BRIGHT_BG_B)

    def _build_idle_bg(self):
        c = self.canvas
        w, h = self.w, self.h
        m = self.margin
        c.clear(BG_DARK)

        grid_col = blend(BG_DARK, GREEN, 0.13)
        cross_col = blend(BG_DARK, NEUTRAL, 0.18)
        step = max(16, min(w, h) // 10)
        for x in range(0, w, step):
            c.fill_rect(x, 0, 1, h, grid_col)
        for y in range(0, h, step):
            c.fill_rect(0, y, w, 1, grid_col)

        for x in range(step, w, step * 2):
            for y in range(step, h, step * 3):
                c.fill_rect(x - 2, y, 5, 1, cross_col)
                c.fill_rect(x, y - 2, 1, 5, cross_col)

        c.stroke_rect(m, m, w - m * 2, h - m * 2, blend(BG_DARK, GREEN, 0.42), thick=max(1, m // 4))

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

        tab_col = blend(BG_DARK, TEAL, 0.65)
        tab_len = max(5, m)
        for frac in (0.25, 0.5, 0.75):
            py = int(m + (h - m * 2) * frac)
            c.fill_rect(m, py, tab_len, ct, tab_col)
            c.fill_rect(w - m - tab_len, py, tab_len, ct, tab_col)

        if self.portrait:
            s_tag = max(1, w // 140)
            c.draw_text("[ PART A1 - HAMBURG ]", w // 2, int(h * 0.032), s_tag, GREEN)
            s_motto = max(2, w // 96)
            c.draw_text("MODEL CITIZENS", w // 2, int(h * 0.195), s_motto, NEUTRAL)
        else:
            left_cx = int(w * 0.19)
            s_motto = max(2, h // 96)
            c.draw_text("MODEL CITIZENS", left_cx, int(h * 0.66), s_motto, NEUTRAL)

        return bytearray(c.buf)

    def _build_bright_call_bg(self, base_col):
        c = self.canvas
        w, h = self.w, self.h
        c.clear(base_col)

        grid_col = blend(base_col, GREEN, 0.18)
        step = max(20, min(w, h) // 10)
        for x in range(0, w, step):
            c.fill_rect(x, 0, 1, h, grid_col)
        for y in range(0, h, step):
            c.fill_rect(0, y, w, 1, grid_col)

        m = self.margin + 4
        clen = max(16, min(w, h) // 11)
        ct = max(3, min(w, h) // 65)
        c.fill_rect(m, m, clen, ct, BRIGHT_INK)
        c.fill_rect(m, m, ct, clen, BRIGHT_INK)
        c.fill_rect(w - m - clen, m, clen, ct, BRIGHT_INK)
        c.fill_rect(w - m - ct, m, ct, clen, BRIGHT_INK)
        c.fill_rect(m, h - m - ct, clen, ct, BRIGHT_INK)
        c.fill_rect(m, h - m - clen, ct, clen, BRIGHT_INK)
        c.fill_rect(w - m - clen, h - m - ct, clen, ct, BRIGHT_INK)
        c.fill_rect(w - m - ct, h - m - clen, ct, clen, BRIGHT_INK)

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

    def _draw_40c3_logo(self, x, y, box_w, box_h, t):
        c = self.canvas
        chars = ["4", "0", "C", "3"]
        total_cols = 4 * 7 + 3
        px = max(2, min(box_w // total_cols, box_h // 10))
        draw_w = px * total_cols
        draw_h = px * 10
        ox = x + (box_w - draw_w) // 2
        oy = y + (box_h - draw_h) // 2
        cols = [GREEN, TEAL, HOT_PINK, AMBER]
        gap = 1 if px >= 4 else 0

        for ci, ch in enumerate(chars):
            rows = GLYPHS_40C3[ch]
            bx0 = ox + ci * 8 * px
            for ry, line in enumerate(rows):
                for rx, bit in enumerate(line):
                    if bit == "#":
                        wave = math.sin(t * 3.0 - ci * 0.9 - (rx + ry) * 0.25)
                        col = NEUTRAL if wave > 0.86 else cols[ci]
                        c.fill_rect(bx0 + rx * px, oy + ry * px, px - gap, px - gap, col)

    def _draw_color_strip(self, x, y, w, h, t):
        c = self.canvas
        n = len(PALETTE)
        gap = max(2, w // 55)
        seg_w = (w - gap * (n - 1)) // n
        active = int(abs(t) * 4.5) % n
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

            ls_top = max(2, w // 70)
            ls_hero = max(3, w // 58)
            ls_sub = max(2, w // 86)

            c.draw_text("CONNECTED", x + w // 2, y + int(h * 0.32), ls_top, label_col, bold=True)
            c.draw_text("TO DECT", x + w // 2, y + int(h * 0.43), ls_hero, num_col, bold=True)

            div_w = int(w * 0.68)
            div_col = HOT_PINK if blink_on else scale_col(TEAL, 0.35)
            c.fill_rect(x + (w - div_w) // 2, y + int(h * 0.56), div_w, max(2, h // 140), div_col)

            c.draw_text("(LUXERIA", x + w // 2, y + int(h * 0.62), ls_sub, sub_col)
            c.draw_text("ANALOG", x + w // 2, y + int(h * 0.72), ls_sub, urg_col)
            c.draw_text("TELEPHONE)", x + w // 2, y + int(h * 0.82), ls_sub, sub_col)
        else:
            sc = max(1.0, h / 160.0)
            icon_x = x + int(w * 0.13)
            self._draw_phone_icon(icon_x, y + h // 2, sc, t, blink_on)

            text_cx = x + int(w * 0.60)
            text_w = int(w * 0.74)
            ls_hero = max(3, min(text_w // 115, h // 42))
            ls_sub = max(2, min(text_w // 160, h // 64))
            c.draw_text("CONNECTED TO DECT", text_cx, y + int(h * 0.24), ls_hero, num_col, bold=True)
            c.draw_text("(LUXERIA ANALOG TELEPHONE)", text_cx, y + int(h * 0.58), ls_sub, sub_col)

    def _draw_bottom_bars(self, x, y, w, h, t):
        c = self.canvas
        bars = 14
        gap = max(2, w // 55)
        bw = max(2, (w - gap * (bars - 1)) // bars)
        bar_area_h = int(h * 0.64)
        seg_h = max(3, bar_area_h // 11)
        seg_gap = max(2, seg_h // 2)
        base_y = y + bar_area_h

        for i in range(bars):
            lvl = 0.22 + 0.78 * abs(math.sin(t * 2.6 + i * 0.52) * math.cos(t * 1.15 - i * 0.31))
            bh = max(seg_h, int(bar_area_h * lvl))
            bx = x + i * (bw + gap)
            col = PALETTE[i % len(PALETTE)]
            cur = 0
            while cur + seg_h <= bh:
                c.fill_rect(bx, base_y - cur - seg_h, bw, seg_h, col)
                cur += seg_h + seg_gap

        dot = "*" if int(t * 2.5) % 2 == 0 else " "
        fs = max(1, w // 125)
        c.draw_text(f"{dot} TEL: 5891 - 40C3 {dot}", x + w // 2, y + h - 9 * fs, fs, AMBER)

    def _draw_mic_icon(self, cx, cy, scale, t, bg_col):
        c = self.canvas
        mw = int(20 * scale)
        mh = int(32 * scale)
        c.fill_rect(cx - mw // 2, cy - mh // 2 - int(4 * scale), mw, mh, BRIGHT_INK)
        for gy in range(3):
            yy = cy - mh // 2 + int((3 + gy * 7) * scale)
            c.fill_rect(cx - mw // 2 + int(4 * scale), yy, mw - int(8 * scale), max(2, int(2.5 * scale)), AMBER)
        uw = int(32 * scale)
        uy = cy + int(2 * scale)
        uh = int(16 * scale)
        th = max(3, int(3.5 * scale))
        c.fill_rect(cx - uw // 2, uy, th, uh, BRIGHT_INK)
        c.fill_rect(cx + uw // 2 - th, uy, th, uh, BRIGHT_INK)
        c.fill_rect(cx - uw // 2, uy + uh - th, uw, th, BRIGHT_INK)
        c.fill_rect(cx - th // 2, uy + uh, th, int(10 * scale), BRIGHT_INK)
        c.fill_rect(cx - int(14 * scale), uy + uh + int(9 * scale), int(28 * scale), th, BRIGHT_INK)

        wp = (t * 3.2) % 1.0
        for i in range(4):
            p = (wp + i * 0.25) % 1.0
            rad = (24.0 + p * 44.0) * scale
            fade = 1.0 - p
            base_c = BRIGHT_PINK if i % 2 == 0 else BRIGHT_ORG
            acol = blend(bg_col, base_c, fade)
            arc_th = max(3, int(3.5 * scale))
            c.draw_arc_dots(cx, cy - int(4 * scale), rad, -0.65, 0.65, acol, thick=arc_th, steps=11)
            c.draw_arc_dots(cx, cy - int(4 * scale), rad, math.pi - 0.65, math.pi + 0.65, acol, thick=arc_th, steps=11)

    def _draw_bright_call_screen(self, t):
        c = self.canvas
        w, h = self.w, self.h

        phase_a = ((t * 2.2) % 1.0) < 0.5
        bg_col = BRIGHT_BG_A if phase_a else BRIGHT_BG_B
        c.buf[:] = self.bg_call_a if phase_a else self.bg_call_b

        bw = max(8, min(w, h) // 36)
        stripe_cols = [BRIGHT_PINK, ORANGE, AMBER, BRIGHT_GRN, TEAL]
        seg = max(24, min(w, h) // 12)
        shift = int(t * 220)
        for x in range(0, w, seg):
            idx_t = ((x + shift) // seg) % len(stripe_cols)
            idx_b = ((x - shift) // seg) % len(stripe_cols)
            c.fill_rect(x, 0, seg, bw, stripe_cols[idx_t])
            c.fill_rect(x, h - bw, seg, bw, stripe_cols[idx_b])
        for y in range(bw, h - bw, seg):
            idx_l = ((y - shift) // seg) % len(stripe_cols)
            idx_r = ((y + shift) // seg) % len(stripe_cols)
            c.fill_rect(0, y, bw, seg, stripe_cols[idx_l])
            c.fill_rect(w - bw, y, bw, seg, stripe_cols[idx_r])

        pad = bw + 14
        inner_w = w - pad * 2
        flash = ((t * 3.0) % 1.0) < 0.65

        if self.portrait:
            ban_h = int(h * 0.085)
            ban_y = int(h * 0.045)
            ban_col = BRIGHT_PINK if flash else BRIGHT_ORG
            c.fill_rect(pad, ban_y, inner_w, ban_h, ban_col)
            c.stroke_rect(pad, ban_y, inner_w, ban_h, BRIGHT_INK, thick=4)
            s_onair = max(3, inner_w // 78)
            c.draw_text("(( ON AIR ))", w // 2, ban_y + (ban_h - 7 * s_onair) // 2, s_onair, WHITE, bold=True)

            sc = max(1.0, inner_w / 220.0)
            self._draw_mic_icon(w // 2, int(h * 0.215), sc, t, bg_col)

            s_huge = max(5, inner_w // 38)
            s_med = max(4, inner_w // 52)
            c.draw_text("TALK", w // 2, int(h * 0.305), s_huge, BRIGHT_INK, bold=True)
            c.draw_text("LOUD", w // 2, int(h * 0.382), s_huge, BRIGHT_PINK if flash else BRIGHT_INK, bold=True)
            c.draw_text("AND", w // 2, int(h * 0.460), s_med, BRIGHT_TEAL, bold=True)
            c.draw_text("CLEARLY!", w // 2, int(h * 0.520), s_med, BRIGHT_INK, bold=True)

            wv_y = int(h * 0.615)
            wv_h = int(h * 0.055)
            bars = 18
            gap = 4
            bar_w = max(4, (inner_w - gap * (bars - 1)) // bars)
            for i in range(bars):
                amp = 0.2 + 0.8 * abs(math.sin(t * 7.5 + i * 0.65) * math.cos(t * 3.8 - i * 0.35))
                bh = max(6, int(wv_h * amp))
                bx = pad + i * (bar_w + gap)
                by = wv_y + (wv_h - bh) // 2
                c.fill_rect(bx, by, bar_w, bh, stripe_cols[i % len(stripe_cols)])

            box_y = int(h * 0.695)
            box_h = int(h * 0.215)
            box_bg = AMBER if flash else WHITE
            c.fill_rect(pad, box_y, inner_w, box_h, box_bg)
            c.stroke_rect(pad, box_y, inner_w, box_h, BRIGHT_INK, thick=5)
            c.stroke_rect(pad + 7, box_y + 7, inner_w - 14, box_h - 14, BRIGHT_PINK, thick=3)

            s_sub = max(4, inner_w // 54)
            c.draw_text("MUMBLING", w // 2, box_y + int(box_h * 0.14), s_sub, BRIGHT_INK, bold=True)
            c.draw_text("ISNT AN", w // 2, box_y + int(box_h * 0.43), s_sub, BRIGHT_PINK, bold=True)
            c.draw_text("OPTION!", w // 2, box_y + int(box_h * 0.72), s_sub, BRIGHT_INK, bold=True)

            s_ft = max(2, inner_w // 125)
            c.draw_text("* 40C3 LIVE CALL 5891 *", w // 2, int(h * 0.938), s_ft, BRIGHT_TEAL, bold=True)
        else:
            left_w = int(inner_w * 0.24)
            sc = max(1.0, h / 220.0)
            self._draw_mic_icon(pad + left_w // 2, h // 2, sc, t, bg_col)

            tx = pad + left_w + 16
            tw = inner_w - left_w - 16
            tcx = tx + tw // 2

            ban_h = int(h * 0.17)
            c.fill_rect(tx, pad, tw, ban_h, BRIGHT_PINK if flash else BRIGHT_ORG)
            s_onair = max(2, min(tw // 90, ban_h // 11))
            c.draw_text("(( ON AIR - CALL ACTIVE ))", tcx, pad + (ban_h - 7 * s_onair) // 2, s_onair, WHITE, bold=True)

            s_big = max(3, min(tw // 125, h // 48))
            c.draw_text("TALK LOUD AND CLEARLY!", tcx, int(h * 0.34), s_big, BRIGHT_INK, bold=True)

            box_y = int(h * 0.56)
            box_h = int(h * 0.30)
            c.fill_rect(tx, box_y, tw, box_h, AMBER if flash else WHITE)
            c.stroke_rect(tx, box_y, tw, box_h, BRIGHT_INK, thick=4)
            s_sub = max(3, min(tw // 140, box_h // 14))
            c.draw_text(
                "MUMBLING ISNT AN OPTION!",
                tcx,
                box_y + (box_h - 7 * s_sub) // 2,
                s_sub,
                BRIGHT_PINK if flash else BRIGHT_INK,
                bold=True,
            )

        return c.buf

    def render(self, t, call_active=False):
        if call_active:
            return self._draw_bright_call_screen(t)

        c = self.canvas
        w, h = self.w, self.h
        c.buf[:] = self.bg_idle

        m = self.margin
        perim = 2 * ((w - m * 2) + (h - m * 2))
        runners = [GREEN, TEAL, HOT_PINK, AMBER]
        r_sz = max(4, min(w, h) // 45)
        for idx, col in enumerate(runners):
            rx, ry = self._point_on_frame(t * 180.0 + (idx / len(runners)) * perim)
            c.fill_rect(rx - r_sz, ry - r_sz, r_sz * 2, r_sz * 2, col)

        pad = max(14, min(w, h) // 13)
        if self.portrait:
            inner_w = w - pad * 2
            self._draw_40c3_logo(pad, int(h * 0.068), inner_w, int(h * 0.11), t)
            self._draw_color_strip(pad + 4, int(h * 0.232), inner_w - 8, max(5, h // 95), t)

            card_y = int(h * 0.27)
            card_h = int(h * 0.45)
            self._draw_callout_card(pad - 2, card_y, inner_w + 4, card_h, t)

            self._draw_color_strip(pad + 4, int(h * 0.745), inner_w - 8, max(5, h // 105), -t)
            self._draw_bottom_bars(pad, int(h * 0.785), inner_w, int(h * 0.175), t)
        else:
            left_w = int(w * 0.34)
            self._draw_40c3_logo(pad, int(h * 0.14), left_w - pad, int(h * 0.44), t)
            self._draw_color_strip(pad + 4, int(h * 0.80), left_w - pad - 8, max(5, h // 32), t)
            self._draw_callout_card(left_w + 10, pad + 6, w - left_w - pad - 16, h - (pad + 6) * 2, t)

        beam_y = int((t * 120.0) % (h + 40)) - 20
        if 0 <= beam_y < h:
            c.fill_rect(m, beam_y, w - m * 2, max(1, h // 320), blend(BG_DARK, GREEN, 0.25))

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
    ap.add_argument("--fast", action="store_true", help="Faster blinking rhythm in idle mode")
    ap.add_argument("--api-url", default="http://127.0.0.1:8080/", help="Intercom status API URL")
    ap.add_argument("--api-token", default="", help="Intercom API X-Token (or use DINGDONG_TOKEN / --api-token-file)")
    ap.add_argument("--api-token-file", default="~/.dingdong_token", help="File containing X-Token (default: ~/.dingdong_token)")
    ap.add_argument("--force-call", action="store_true", help="Force bright call-active animation (for testing)")
    ap.add_argument("--test-ppm", default="", help="Render a preview PPM file instead of writing to /dev/fb0")
    ap.add_argument("--test-size", default="400x1280", help="Preview size WxH for --test-ppm")
    ap.add_argument("--test-time", type=float, default=0.2, help="Timestamp in seconds for --test-ppm")
    ap.add_argument("--test-call", action="store_true", help="Render bright ON-AIR call screen in --test-ppm")
    args = ap.parse_args()

    if args.test_ppm:
        tw, th = (int(v) for v in args.test_size.lower().split("x"))
        rend = Congress40C3Renderer(tw, th, bpp=32, r_off=16, g_off=8, b_off=0, fast_blink=args.fast)
        buf = rend.render(args.test_time, call_active=args.test_call)
        write_ppm(args.test_ppm, buf, tw, th)
        print(f"Wrote preview {tw}x{th} (call={args.test_call}) to {args.test_ppm}")
        return

    token = load_token(args.api_token, args.api_token_file)
    fd, xres, yres, bpp, stride, r_off, g_off, b_off = query_fb_info(args.fb)
    Bpp = bpp // 8
    fb_size = stride * yres
    print(
        f"40C3 Display active on {args.fb}: {xres}x{yres} @ {bpp}bpp "
        f"(stride={stride}, rot={args.rotate}°, call_api={'enabled' if token else 'disabled'})",
        flush=True,
    )

    qt = (args.rotate // 90) % 4
    rw, rh = (yres, xres) if (qt % 2 == 1) else (xres, yres)
    rend = Congress40C3Renderer(rw, rh, bpp=bpp, r_off=r_off, g_off=g_off, b_off=b_off, fast_blink=args.fast)

    poller = CallStatusPoller(args.api_url, token, interval=0.25)
    if not args.force_call:
        poller.start()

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

    try:
        while running:
            t_frame = time.monotonic()
            t = t_frame - t0
            is_call = args.force_call or poller.call_active
            buf = rend.render(t, call_active=is_call)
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
        poller.stop()
        fb_mem.seek(0)
        fb_mem.write(bytes(fb_size))
        fb_mem.close()
        os.close(fd)
        set_console_cursor(True)
        print("Stopped cleanly.", flush=True)


if __name__ == "__main__":
    main()
