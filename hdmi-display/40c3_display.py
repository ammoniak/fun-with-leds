#!/usr/bin/env python3
"""
40C3 ("Model Citizens") HDMI Framebuffer Display for Raspberry Pi OS Lite (/dev/fb0).
- Idle (on-hook): blinking "TAKE OFF PHONE FOR ANIMATION"
- Off-hook (active phone call): "PLEASE DIAL 1-2-3-4-5-6-7-8-9 OR 0" + "ONLY 1 NUMBER!" + "FOR ANIMATIONS"
- Number dialed / clip triggered: "YOU SUCCESSFULLY DIALED <N>" + matching pixel-art animation
  for every clip (Rickroll, Pippi Langstrumpf, Explosion, Pink Fluffy Unicorns, Unattended Luggage,
  WLAN Kabel, Doener mit allem, Windows XP Error, Tetris, Simpsons, Elevator, Jeannie, Happy Cat,
  Umparken, Train/SBB, Fahrplan, Live On-Air, and any random clip).
"""

import argparse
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
import traceback
import urllib.parse

# --- Official 40C3 "Model Citizens" Palette (R, G, B) ---
BG_DARK      = (3, 14, 3)
BG_CARD_ON   = (36, 8, 24)
BG_CARD_OFF  = (6, 18, 8)
BG_DIAL      = (3, 14, 20)
BG_DIAL_CARD = (7, 26, 34)
BG_RICK      = (16, 4, 20)
BG_RICK_ON   = (48, 10, 34)
BG_RICK_ALT  = (28, 12, 42)
SHADOW_DARK  = (4, 6, 10)
NEUTRAL      = (223, 238, 213)
WHITE        = (250, 252, 248)
GREEN        = (117, 215, 75)
TEAL         = (19, 210, 195)
PERIWINKLE   = (153, 159, 205)
LAVENDER     = (183, 143, 191)
HOT_PINK     = (245, 85, 158)
ORANGE       = (245, 135, 45)
AMBER        = (255, 190, 55)
RED_ALERT    = (240, 48, 52)
XP_BLUE      = (14, 46, 148)
XP_BAR       = (32, 96, 232)
SKY_BLUE     = (58, 158, 238)
BROWN        = (148, 86, 38)
DARK_BROWN   = (92, 50, 20)

PALETTE = [GREEN, TEAL, PERIWINKLE, LAVENDER, HOT_PINK, ORANGE, AMBER]

RICKROLL_BPM = 113.46
RICKROLL_BPS = RICKROLL_BPM / 60.0

# Theme classification regexes (aligned with luxeria/speaker.py)
THEME_RULES = [
    ("rickroll",  re.compile(r"rick.?roll", re.IGNORECASE)),
    ("pippi",     re.compile(r"pip+i.?langstrumpf", re.IGNORECASE)),
    ("explosion", re.compile(r"(explo|bomb|boom|nuk|atom|deton|blast)", re.IGNORECASE)),
    ("unicorns",  re.compile(r"(fluffy|unicorn|einhorn)", re.IGNORECASE)),
    ("luggage",   re.compile(r"(gep(ae|ä|a)ck|koffer|luggage)", re.IGNORECASE)),
    ("wlan",      re.compile(r"(wlan|wi-?fi)", re.IGNORECASE)),
    ("doener",    re.compile(r"(d(oe|ö|o)ner|alem|kebab|kebap|allem)", re.IGNORECASE)),
    ("winxp",     re.compile(r"(windows|win.?xp|xp.?err|bsod|boot.?fehler)", re.IGNORECASE)),
    ("tetris",    re.compile(r"tetris", re.IGNORECASE)),
    ("simpsons",  re.compile(r"simpson", re.IGNORECASE)),
    ("fahrstuhl", re.compile(r"fahrstuhl", re.IGNORECASE)),
    ("jeannie",   re.compile(r"jeannie", re.IGNORECASE)),
    ("meow",      re.compile(r"meow", re.IGNORECASE)),
    ("umparken",  re.compile(r"(umpark|schieben)", re.IGNORECASE)),
    ("timetable", re.compile(r"(^@?fahrplan$|^@?vortrag$)", re.IGNORECASE)),
    ("live",      re.compile(r"(^@?live$|^@?speech$|^@?message$|^@?chime$)", re.IGNORECASE)),
    ("train",     re.compile(r"(zug|train|sbb|bls|ysebahn|transalpi|zueg|betriebsschluss|personal|mangel|ansage|mind.?the.?gap|^d_h1|^g_bls)", re.IGNORECASE)),
]

# Pixel-art dancing Rick Astley (15x17, two poses; mirrored on beats 3 & 4)
RICK_COLORS = {
    "H": (210, 88, 28),
    "h": (245, 135, 45),
    "S": (255, 196, 150),
    "G": (18, 16, 28),
    "M": (245, 85, 158),
    "C": (238, 212, 162),
    "c": (198, 170, 122),
    "T": (19, 210, 195),
    "P": (38, 44, 68),
    "W": (235, 242, 235),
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

# Pippi Langstrumpf sprite (19x14) with sideways braids
PIPPI_COLORS = {
    "R": (230, 78, 25),
    "O": (250, 130, 35),
    "B": (60, 190, 240),   # hair bows
    "S": (255, 206, 162),
    "E": (24, 34, 48),
    "F": (195, 95, 45),    # freckles
    "M": (235, 55, 95),
    "G": (95, 205, 75),
    "Y": (255, 205, 55),
}
PIPPI_POSES = [
    [
        "......OOOOOOO......",
        ".....ORRRRRRRO.....",
        "....RRRRRRRRRRR....",
        "...B.RSSSSSSSR.B...",
        ".RRR.SSESSSESS.RRR.",
        "RR...SSFSSSFSS...RR",
        "R....SSSMMMSSS....R",
        "......SSSSSSS......",
        ".......SSSSS.......",
        ".....GGGGYGGGG.....",
        "....GGGGYYYGGGG....",
        "...S.GGGGYGGGG.S...",
        ".....GGGGGGGGG.....",
        "......RR...GG......",
    ],
    [
        "R.....OOOOOOO.....R",
        "RR...ORRRRRRRO...RR",
        ".RRR.RRRRRRRRR.RRR.",
        "...B.RSSSSSSSR.B...",
        ".....SSESSSESS.....",
        ".....SSFSSSFSS.....",
        ".....SSSMMMSSS.....",
        "......SMMMMMS......",
        ".......SSSSS.......",
        "...S.GGGGYGGGG.S...",
        "....GGGGYYYGGGG....",
        ".....GGGGYGGGG.....",
        ".....GGGGGGGGG.....",
        ".....GG.....RR.....",
    ],
]

# Pink Fluffy Unicorn sprite (16x14)
UNICORN_COLORS = {
    "Y": (255, 220, 75),   # golden horn
    "P": (252, 132, 192),  # pink body
    "H": (245, 70, 155),   # dark pink mane/tail
    "L": (205, 155, 235),  # lavender fluff
    "W": (250, 250, 252),
    "E": (24, 16, 32),
}
UNICORN_SPRITE = [
    "............Y...",
    "...........YY...",
    ".........HHPP...",
    "........HLPPPP..",
    ".......HLPPWEPP.",
    ".......HLPPPPPP.",
    "..HHH..HPPPPP...",
    ".HLLLHPPPPPP....",
    "HLL..PPPPPPPP...",
    "HL...PPPPPPPP...",
    ".....PP....PP...",
    "....PP......PP..",
    "....YY......YY..",
]

# Happy 40C3 Winkekatze (15x14)
CAT_COLORS = {
    "W": (245, 242, 230),
    "O": (245, 145, 45),
    "E": (24, 20, 30),
    "P": (250, 110, 165),  # rosy cheeks & ears
    "R": (230, 50, 55),    # red collar
    "G": (255, 205, 50),   # gold bell/coin
}
CAT_SPRITE = [
    "..WW.......WW..",
    ".WPWW.....WWPW.",
    ".WWWWWWWWWWWWW.",
    "WWWWWWWWWWWWWWW",
    "WW.E.WWWWW.E.WW",
    "WE...EWWE...EWW",
    "WWPPWWW.WWWPPWW",
    "WWWW.E...E.WWWW",
    "WWWWW.EEE.WWWWW",
    ".WWWWWWWWWWWWW.",
    "..RRRRGGGRRRR..",
    ".WWWWWWWWWWWWW.",
    ".WW.WWWWWWW.WW.",
    "..WW.......WW..",
]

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
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "[": [".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."],
    "]": [".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "*": [".....", "..#..", ".###.", "..#..", ".....", ".....", "....."],
    "#": [".#.#.", "#####", ".#.#.", ".#.#.", "#####", ".#.#.", "....."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def blend(c1, c2, t):
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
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


def fit_scale(text, max_w, preferred, min_scale=1):
    if not text:
        return preferred
    cols = max(1, 6 * len(text) - 1)
    return max(min_scale, min(preferred, int(max_w) // cols))


def classify_sound(sound):
    """Map any clip/sound string to one of our visual animation themes."""
    if not sound:
        return "generic"
    clean = sound[5:] if sound.startswith("clip:") else sound
    for theme, pat in THEME_RULES:
        if pat.search(clean):
            return theme
    return "generic"


def split_clip_title(sound):
    """Turn an arbitrary clip name into 1-2 clean uppercase display lines."""
    clean = sound[5:] if sound.startswith("clip:") else sound
    clean = clean.lstrip("@")
    clean = re.sub(r"[-_]+", " ", clean).strip().upper()
    clean = re.sub(r"[^A-Z0-9 !?.*+-]", "", clean)
    words = clean.split()
    if not words:
        return "SOUND", "ACTIVE"
    if len(words) == 1:
        w = words[0]
        if len(w) <= 10:
            return w, "AUDIO CLIP"
        return w[:10], w[10:20]
    best_a, best_b = words[0], " ".join(words[1:])
    best_diff = 999
    for i in range(1, len(words)):
        a = " ".join(words[:i])
        b = " ".join(words[i:])
        diff = abs(len(a) - len(b))
        if diff < best_diff:
            best_a, best_b, best_diff = a, b, diff
    return best_a[:16], best_b[:16]


THEME_META = {
    "rickroll":  ("YOU GOT", "RICKROLLED", "NEVER GONNA", "GIVE YOU UP!", BG_RICK_ON, HOT_PINK, AMBER),
    "pippi":     ("PIPPI", "LANGSTRUMPF", "2 X 3 MACHT 4", "WIDDEWIDDEWITT!", (38, 18, 8), ORANGE, GREEN),
    "explosion": ("KABOOM!", "EXPLOSION!", "DANGER ZONE", "SHOCKWAVE!", (44, 8, 6), RED_ALERT, AMBER),
    "unicorns":  ("PINK FLUFFY", "UNICORNS!", "DANCING ON", "RAINBOWS!", (44, 10, 38), HOT_PINK, TEAL),
    "luggage":   ("UNATTENDED", "LUGGAGE!", "BITTE GEPAECK", "BEAUFSICHTIGEN", (32, 20, 8), AMBER, ORANGE),
    "wlan":      ("WLAN KABEL", "WIRELESS?!", "100 PCT PURE", "AIR COPPER", (8, 28, 36), TEAL, AMBER),
    "doener":    ("DOENER", "MIT ALLEM!", "ALEM IST HEUTE", "NICHT DA!", (40, 16, 8), ORANGE, AMBER),
    "winxp":     ("WINDOWS XP", "ERROR!", "TASK FAILED", "SUCCESSFULLY", XP_BLUE, WHITE, AMBER),
    "tetris":    ("TETRIS", "ARCADE!", "KOROBEINIKI", "LINE CLEAR!", (14, 10, 38), TEAL, AMBER),
    "simpsons":  ("THE", "SIMPSONS!", "MMM... DONUTS!", "SPRINGFIELD", (16, 42, 68), AMBER, HOT_PINK),
    "fahrstuhl": ("ELEVATOR", "GOING DOWN!", "HOLD ON TIGHT", "FLOOR ALERT", (22, 18, 34), AMBER, RED_ALERT),
    "jeannie":   ("I DREAM OF", "JEANNIE!", "MAGIC BOTTLE", "WISH GRANTED", (42, 8, 36), HOT_PINK, AMBER),
    "meow":      ("HAPPY CAT", "MEOW! :D", "WINKEKATZE", "LUXERIA 40C3", (34, 14, 28), HOT_PINK, AMBER),
    "umparken":  ("SCHIEBEN !=", "UMPARKEN!", "CH 123456", "NICHT ERLAUBT", (26, 20, 10), AMBER, RED_ALERT),
    "train":     ("TRANSALPIN", "BAHN ANSAGE", "GLEIS INFO", "BITTE ZURUECK", (12, 24, 40), AMBER, TEAL),
    "timetable": ("CONGRESS", "FAHRPLAN", "UPCOMING TALKS", "40C3 HAMBURG", (10, 28, 26), TEAL, GREEN),
    "live":      ("LIVE ON AIR", "HORN ACTIVE", "SPEAKING NOW", "LISTEN UP!", (44, 6, 12), RED_ALERT, AMBER),
}


def _lookup_intercom_uid():
    try:
        import pwd  # only on Linux; the preview works without it
        return pwd.getpwnam("intercom").pw_uid
    except (ImportError, KeyError):
        return None


INTERCOM_UID = _lookup_intercom_uid()


def _proc_playing_sound():
    """Fallback: inspect /proc for running aplay clip process and return clip stem or None."""
    if not os.path.isdir("/proc"):
        return None
    try:
        entries = os.listdir("/proc")
    except OSError:
        return None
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
        if not parts or os.path.basename(parts[0]) != "aplay":
            continue
        for arg in reversed(parts[1:]):
            if arg.lower().endswith(".wav"):
                stem = os.path.splitext(os.path.basename(arg))[0]
                if stem != "gong":
                    return stem
    return None


def _proc_sip_call_active(udp_path="/proc/net/udp", target_uid=INTERCOM_UID):
    """Fallback: detect an active SIP/RTP call via /proc/net/udp."""
    try:
        with open(udp_path, "r", encoding="utf-8") as f:
            lines = f.readlines()[1:]
    except OSError:
        return False

    sip_uid = target_uid
    sip_ip = None
    rows = []
    for line in lines:
        cols = line.split()
        if len(cols) < 8:
            continue
        local_ip = cols[1].split(":")[0]
        rem_addr = cols[2]
        st = cols[3]
        try:
            uid = int(cols[7])
        except ValueError:
            continue
        rows.append((uid, local_ip, rem_addr, st))
        if st == "01" and rem_addr.upper().endswith(":13C4"):
            if sip_uid is None:
                sip_uid = uid
            if uid == sip_uid:
                sip_ip = local_ip

    if sip_uid is None:
        return False

    for uid, local_ip, rem_addr, _st in rows:
        if uid == sip_uid and rem_addr == "00000000:0000" and local_ip not in ("00000000", "0100007F"):
            if sip_ip is None or local_ip == sip_ip:
                return True
    return False


class DisplayState:
    def __init__(self, mode="idle", sound="", theme="generic", dialed_digit="", bad_digit="", keys=None):
        self.mode = mode               # "idle" | "offhook" | "bad_digit" | "active"
        self.sound = sound
        self.theme = theme
        self.dialed_digit = dialed_digit
        self.bad_digit = bad_digit
        self.keys = keys or {}


class IntercomDetector:
    """Polls http://127.0.0.1:8080/display (with /proc fallbacks) for calls, dialed digits, and clips."""

    POLL_S = 0.20
    MIN_SHOW_S = 4.5
    HOLD_SHOW_S = 0.6
    MAX_SHOW_S = 120.0
    BAD_DIGIT_S = 3.5
    HOLD_CALL_S = 0.35

    def __init__(self, api_url="", api_token="", api_token_file=""):
        self.api_url = api_url or "http://127.0.0.1:8080/display"
        self.api_token = api_token.strip()
        self.api_token_file = api_token_file
        self._state = DisplayState()
        self._seen_dial_ts = None
        self._dial_digit = ""
        self._dial_sound = ""
        self._dial_mono = -1e9
        self._bad_digit = ""
        self._bad_until = -1e9
        self._anim_sound = ""
        self._anim_since = -1e9
        self._anim_until = -1e9
        self._expired_sound = ""  # was shown for MAX_SHOW_S and still plays
        self._expired_seen = -1e9
        self._call_until = -1e9
        self._keys = {}
        self._stop = False

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self._stop = True

    @property
    def state(self):
        return self._state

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

    def _fetch_api(self, conn_box):
        parsed = urllib.parse.urlsplit(self.api_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        paths = [parsed.path or "/display"]
        if paths[0] == "/display":
            paths.append("/")
        token = self._read_token()
        headers = {"X-Token": token} if token else {}

        for path in paths:
            for _ in range(2):
                conn = conn_box[0]
                try:
                    if conn is None:
                        cls = http.client.HTTPSConnection if parsed.scheme == "https" else http.client.HTTPConnection
                        conn = cls(host, port, timeout=1.2)
                        conn_box[0] = conn
                    conn.request("GET", path, headers=headers)
                    resp = conn.getresponse()
                    body = resp.read()
                    if resp.status == 404 and path == "/display":
                        break
                    if resp.status != 200:
                        return None
                    return json.loads(body)
                except Exception:
                    if conn_box[0] is not None:
                        try:
                            conn_box[0].close()
                        except Exception:
                            pass
                        conn_box[0] = None
        return None

    def step(self, info, proc_sound, udp_calling, now_mono, now_wall):
        """Pure state update step (unit-testable)."""
        api_calling = False
        active_sound = ""

        if isinstance(info, dict) and info.get("ok"):
            if "calling" in info:
                api_calling = bool(info.get("calling"))
            elif isinstance(info.get("phone"), dict):
                api_calling = bool(info["phone"].get("calling"))

            if isinstance(info.get("keys"), dict):
                self._keys = {str(k): str(v) for k, v in info["keys"].items()}

            if info.get("talking"):
                active_sound = "@live"
            else:
                snd = str(info.get("sound") or "")
                ply = str(info.get("playing") or "")
                if snd and snd != "@chime":
                    active_sound = snd
                elif ply.startswith("clip:"):
                    active_sound = ply[5:]
                elif ply in ("message", "speech", "vortrag"):
                    active_sound = "@" + ply

            dialed = info.get("dialed")
            if isinstance(dialed, dict) and dialed.get("digit") is not None:
                dts = dialed.get("time")
                if dts is not None and dts != self._seen_dial_ts:
                    self._seen_dial_ts = dts
                    age = max(0.0, now_wall - float(dts))
                    digit = str(dialed["digit"])
                    dsound = str(dialed.get("sound") or "")
                    if dialed.get("ok", True):
                        self._dial_digit = digit
                        self._dial_sound = dsound
                        self._dial_mono = now_mono - min(age, self.MAX_SHOW_S)
                        self._bad_until = -1e9
                        self._expired_sound = ""
                        if dsound and age < self.MIN_SHOW_S:
                            self._anim_sound = dsound
                            self._anim_since = self._dial_mono
                            self._anim_until = self._dial_mono + self.MIN_SHOW_S
                    elif age < self.BAD_DIGIT_S:
                        self._bad_digit = digit
                        self._bad_until = now_mono + (self.BAD_DIGIT_S - age)
            elif not api_calling and not udp_calling:
                self._seen_dial_ts = None

        if not active_sound and proc_sound:
            active_sound = proc_sound

        # A sound that was shown for the longest time counts as silent until it has stopped
        if self._expired_sound:
            if active_sound == self._expired_sound:
                self._expired_seen = now_mono
                active_sound = ""
            elif active_sound or now_mono - self._expired_seen > self.HOLD_SHOW_S:
                self._expired_sound = ""

        # Track active sound animation window
        if active_sound:
            if active_sound != self._anim_sound:
                self._anim_sound = active_sound
                self._anim_since = now_mono
                # If a different clip replaced the dialed clip (e.g. pushbutton), clear old dial badge
                if self._dial_sound and active_sound != self._dial_sound:
                    self._dial_digit = ""
                    self._dial_sound = ""
            self._anim_until = min(
                self._anim_since + self.MAX_SHOW_S,
                max(self._anim_since + self.MIN_SHOW_S, now_mono + self.HOLD_SHOW_S),
            )
            if now_mono - self._anim_since >= self.MAX_SHOW_S:
                self._expired_sound, self._expired_seen = active_sound, now_mono
                active_sound = ""

        # Call off-hook state
        if api_calling or udp_calling:
            self._call_until = now_mono + self.HOLD_CALL_S
        offhook = now_mono < self._call_until

        # Decide final DisplayState
        anim_active = bool(self._anim_sound) and (
            bool(active_sound) or now_mono < self._anim_until
        ) and (now_mono - self._anim_since < self.MAX_SHOW_S)
        if not anim_active:
            self._anim_sound = ""  # so the same clip starts afresh when it is played again

        if anim_active:
            show_digit = ""
            if self._dial_digit and (
                self._anim_sound == self._dial_sound or now_mono - self._dial_mono < self.MIN_SHOW_S
            ):
                show_digit = self._dial_digit
            theme = classify_sound(self._anim_sound)
            self._state = DisplayState(
                mode="active",
                sound=self._anim_sound,
                theme=theme,
                dialed_digit=show_digit,
                keys=self._keys,
            )
        elif offhook and now_mono < self._bad_until:
            self._state = DisplayState(
                mode="bad_digit",
                bad_digit=self._bad_digit,
                keys=self._keys,
            )
        elif offhook:
            self._state = DisplayState(
                mode="offhook",
                keys=self._keys,
            )
        else:
            self._dial_digit = ""
            self._dial_sound = ""
            self._state = DisplayState(mode="idle", keys=self._keys)

    def _run(self):
        conn_box = [None]
        last_error = ""
        while not self._stop:
            now_mono = time.monotonic()
            now_wall = time.time()
            try:
                info = self._fetch_api(conn_box)
                proc_sound = _proc_playing_sound()
                udp_calling = _proc_sip_call_active()
                self.step(info, proc_sound, udp_calling, now_mono, now_wall)
            except Exception as e:  # an unexpected answer must not end this thread
                if repr(e) != last_error:
                    last_error = repr(e)
                    print(f"Reading the intercom status failed:\n{traceback.format_exc()}", flush=True)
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

    def fill_circle(self, cx, cy, r, rgb):
        ri = int(r)
        r2 = r * r
        for dy in range(-ri, ri + 1):
            rem = r2 - dy * dy
            if rem >= 0:
                dx = int(math.sqrt(rem))
                self.fill_rect(cx - dx, cy + dy, dx * 2 + 1, 1, rgb)

    def draw_arc_dots(self, cx, cy, r, a_start, a_end, rgb, thick=2, steps=14):
        for i in range(steps + 1):
            a = a_start + (a_end - a_start) * (i / steps)
            px = cx + math.cos(a) * r
            py = cy + math.sin(a) * r
            self.fill_rect(px - thick * 0.5, py - thick * 0.5, thick, thick, rgb)

    def draw_sprite(self, rows, cmap, cx, cy, px, mirror=False):
        h_n = len(rows)
        w_n = len(rows[0])
        ox = cx - (w_n * px) // 2
        oy = cy - (h_n * px) // 2
        for ry, line in enumerate(rows):
            for rx, ch in enumerate(line):
                col = cmap.get(ch)
                if col is not None:
                    dx = (w_n - 1 - rx) if mirror else rx
                    self.fill_rect(ox + dx * px, oy + ry * px, px, px, col)

    def draw_text(self, text, cx, y, scale, rgb, spacing=1, bold=False, char_colors=None):
        text = text.upper()
        glyph_w = 5 * scale
        step = glyph_w + spacing * scale
        total_w = len(text) * step - spacing * scale
        ox = int(cx - total_w * 0.5)
        bw = scale + (1 if bold and scale >= 3 else 0)
        for idx, ch in enumerate(text):
            col = char_colors[idx] if char_colors is not None else rgb
            rows = FONT_5X7.get(ch, FONT_5X7[" "])
            for ry, line in enumerate(rows):
                for rx, bit in enumerate(line):
                    if bit == "#":
                        self.fill_rect(ox + rx * scale, y + ry * scale, bw, scale, col)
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
        self.bg_offhook = self._build_bg(
            bg_col=BG_DIAL,
            accent_col=TEAL,
            tab_accent=GREEN,
            top_tag="[ * LINE CONNECTED * ]",
            top_col=TEAL,
            motto="ONLY 1 DIGIT!",
            motto_col=AMBER,
        )
        self.bg_active = self._build_bg(
            bg_col=BG_RICK,
            accent_col=HOT_PINK,
            tab_accent=AMBER,
            top_tag="[ * ANIMATION LIVE * ]",
            top_col=AMBER,
            motto="LUXERIA * 40C3",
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

    def _draw_card_shell(self, x, y, w, h, fill, border, thick, tk_col):
        c = self.canvas
        c.fill_rect(x, y, w, h, fill)
        c.stroke_rect(x, y, w, h, border, thick=thick)
        ins = max(5, min(w, h) // 32)
        tl = max(9, min(w, h) // 17)
        tt = max(2, thick // 2)
        c.fill_rect(x + ins, y + ins, tl, tt, tk_col)
        c.fill_rect(x + ins, y + ins, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + ins, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + ins, tt, tl, tk_col)
        c.fill_rect(x + ins, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + ins, y + h - ins - tl, tt, tl, tk_col)
        c.fill_rect(x + w - ins - tl, y + h - ins - tt, tl, tt, tk_col)
        c.fill_rect(x + w - ins - tt, y + h - ins - tl, tt, tl, tk_col)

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

    def _draw_dialpad_icon(self, cx, cy, scale, active_slot, keys_map):
        c = self.canvas
        btn_w = max(8, int(13 * scale))
        btn_h = max(6, int(9.5 * scale))
        gap = max(3, int(3.5 * scale))
        pad_w = 3 * btn_w + 2 * gap
        pad_h = 4 * btn_h + 3 * gap
        ox = cx - pad_w // 2
        oy = cy - pad_h // 2

        frame_pad = max(4, int(4.5 * scale))
        c.fill_rect(ox - frame_pad, oy - frame_pad, pad_w + frame_pad * 2, pad_h + frame_pad * 2, BG_DIAL)
        c.stroke_rect(
            ox - frame_pad,
            oy - frame_pad,
            pad_w + frame_pad * 2,
            pad_h + frame_pad * 2,
            TEAL,
            thick=max(2, int(1.6 * scale)),
        )

        layout = [
            ("1", 0), ("2", 1), ("3", 2),
            ("4", 3), ("5", 4), ("6", 5),
            ("7", 6), ("8", 7), ("9", 8),
            ("*", -1), ("0", 9), ("#", -1),
        ]
        txt_s = max(1, int(round(1.1 * scale)))
        for idx, (label, slot) in enumerate(layout):
            r, col_i = divmod(idx, 3)
            bx = ox + col_i * (btn_w + gap)
            by = oy + r * (btn_h + gap)
            enabled = (not keys_map) or (label in keys_map)
            hot = slot == active_slot
            if hot:
                bg, fg = AMBER, SHADOW_DARK
            elif slot >= 0 and enabled:
                bg, fg = blend(BG_DIAL_CARD, TEAL, 0.32), NEUTRAL
            else:
                bg, fg = blend(BG_DIAL_CARD, PERIWINKLE, 0.14), scale_col(PERIWINKLE, 0.55)
            c.fill_rect(bx, by, btn_w, btn_h, bg)
            c.draw_text(label, bx + btn_w // 2, by + (btn_h - 7 * txt_s) // 2, txt_s, fg)

    def _draw_note(self, cx, cy, px, col):
        c = self.canvas
        ox = cx - (7 * px) // 2
        oy = cy - (7 * px) // 2
        for ry, row in enumerate(NOTE_GLYPH):
            for rx, bit in enumerate(row):
                if bit == "#":
                    c.fill_rect(ox + rx * px, oy + ry * px, px, px, col)

    # --- Custom Pixel-Art Stage Renderers for Every Triggered Animation ---

    def _draw_theme_stage(self, theme, cx, cy, px, t):
        c = self.canvas
        if theme == "rickroll":
            beat_pos = t * RICKROLL_BPS
            beat_idx = int(beat_pos)
            pose_idx, mirror = RICK_MOVES[beat_idx % len(RICK_MOVES)]
            bounce = -int(abs(math.sin(beat_pos * math.pi)) * max(2, px))
            sway = int(math.sin(beat_pos * math.pi * 0.5) * px * 1.4)
            spot = blend(BG_RICK_ON, HOT_PINK if beat_idx % 2 == 0 else TEAL, 0.25)
            c.fill_rect(cx - px * 9, cy + px * 7, px * 18, px * 2, spot)
            c.draw_sprite(RICK_POSES[pose_idx], RICK_COLORS, cx + sway, cy + bounce, px, mirror=(mirror < 0))
            np = max(2, (px * 2) // 3)
            ly = cy - int(math.sin(beat_pos * math.pi) * px * 2.5) - px * 2
            ry = cy + int(math.sin(beat_pos * math.pi) * px * 2.5) - px * 2
            self._draw_note(cx - px * 11, ly, np, TEAL if beat_idx % 2 == 0 else AMBER)
            self._draw_note(cx + px * 11, ry, np, HOT_PINK if beat_idx % 2 == 0 else GREEN)

        elif theme == "pippi":
            step = int(t * 4.2)
            bounce = -int(abs(math.sin(t * 6.5)) * px * 1.2)
            c.draw_sprite(PIPPI_POSES[step % 2], PIPPI_COLORS, cx, cy + bounce, px)
            np = max(2, (px * 2) // 3)
            self._draw_note(cx - px * 12, cy - px * 3 + bounce, np, AMBER if step % 2 == 0 else GREEN)
            self._draw_note(cx + px * 12, cy - px * 2 - bounce, np, HOT_PINK if step % 2 == 0 else TEAL)

        elif theme == "explosion":
            phase = (t * 0.85) % 1.0
            max_r = px * 9.5
            r_outer = int(px * 2.5 + phase * max_r)
            c.fill_circle(cx, cy, r_outer, blend(RED_ALERT, DARK_BROWN, phase * 0.6))
            c.fill_circle(cx, cy, int(r_outer * 0.72), ORANGE)
            c.fill_circle(cx, cy, int(r_outer * 0.46), AMBER)
            if phase < 0.65:
                c.fill_circle(cx, cy, int(r_outer * 0.24), WHITE)
            # Flying radial sparks
            for i in range(12):
                ang = i * (math.pi * 2 / 12) + 0.25
                dist = (px * 2.0) + phase * (max_r * 1.35)
                sx = cx + int(math.cos(ang) * dist)
                sy = cy + int(math.sin(ang) * dist)
                scol = WHITE if i % 3 == 0 else (AMBER if i % 2 == 0 else ORANGE)
                c.fill_rect(sx - px // 2, sy - px // 2, max(2, px), max(2, px), scol)

        elif theme == "unicorns":
            # Multi-band rainbow arc
            rb_cols = [RED_ALERT, ORANGE, AMBER, GREEN, TEAL, LAVENDER]
            for i, rcol in enumerate(rb_cols):
                c.draw_arc_dots(cx, cy + px * 7, px * (10.5 - i * 0.9), math.pi + 0.25, 2 * math.pi - 0.25, rcol, thick=max(3, px), steps=20)
            hop = -int(abs(math.sin(t * 7.0)) * px * 2.0)
            sway = int(math.sin(t * 3.5) * px * 2.2)
            mirror = math.cos(t * 3.5) < 0
            c.draw_sprite(UNICORN_SPRITE, UNICORN_COLORS, cx + sway, cy - px + hop, max(2, px - 1), mirror=mirror)

        elif theme == "luggage":
            # Retro suitcase + pulsing warning radar & triangle
            pulse = (t * 2.2) % 1.0
            rad = int((7.0 + pulse * 6.0) * px)
            c.draw_arc_dots(cx, cy, rad, 0, math.pi * 2, blend((32, 20, 8), RED_ALERT, 1.0 - pulse), thick=max(2, px // 2), steps=24)
            sw, sh = px * 13, px * 9
            sx, sy = cx - sw // 2, cy - sh // 2 + px
            c.stroke_rect(cx - px * 3, sy - px * 2, px * 6, px * 3, NEUTRAL, thick=max(2, px // 2))
            c.fill_rect(sx, sy, sw, sh, BROWN)
            c.stroke_rect(sx, sy, sw, sh, AMBER, thick=max(2, px // 2))
            c.fill_rect(sx + px * 3, sy, max(2, px // 2), sh, DARK_BROWN)
            c.fill_rect(sx + sw - px * 3, sy, max(2, px // 2), sh, DARK_BROWN)
            if int(t * 4.5) % 2 == 0:
                c.fill_rect(cx - px * 2, sy + px * 2, px * 4, px * 5, RED_ALERT)
                c.draw_text("!", cx, sy + px * 2 + 2, max(1, px // 2), WHITE)

        elif theme == "wlan":
            # Unplugged RJ45 plug on left + glowing Wi-Fi arcs on right
            plug_x = cx - px * 7 + int(math.sin(t * 5.0) * px)
            c.fill_rect(plug_x - px * 5, cy - px, px * 5, px * 2, PERIWINKLE)
            c.fill_rect(plug_x, cy - px * 2, px * 4, px * 4, AMBER)
            c.stroke_rect(plug_x, cy - px * 2, px * 4, px * 4, WHITE, thick=max(1, px // 3))
            active_ring = int(t * 4.5) % 4
            for i in range(1, 4):
                col = TEAL if i <= active_ring else scale_col(TEAL, 0.3)
                c.draw_arc_dots(cx + px * 2, cy, px * (2.5 * i), -0.85, 0.85, col, thick=max(2, (px * 2) // 3), steps=12)
            if int(t * 5.0) % 2 == 0:
                c.draw_text("?", cx + px * 11, cy - px * 3, max(2, px // 2), HOT_PINK, bold=True)

        elif theme == "doener":
            # Rotating vertical Doener Kebab spit
            c.fill_rect(cx - max(1, px // 2), cy - px * 8, max(2, px), px * 16, NEUTRAL)
            phase = int(t * 8.0)
            for row_i in range(-6, 6):
                half_w = int(px * (5.8 - abs(row_i + 1) * 0.42))
                stripe = (row_i + phase) % 3
                mcol = BROWN if stripe == 0 else (ORANGE if stripe == 1 else DARK_BROWN)
                c.fill_rect(cx - half_w, cy + row_i * px, half_w * 2, px, mcol)
            # Steam wisps rising
            for s_i in (-1, 1):
                sy = cy - px * 6 - int(((t * 3.0 + (0.5 if s_i > 0 else 0.0)) % 1.0) * px * 4)
                c.fill_rect(cx + s_i * px * 6, sy, max(2, px // 2), px * 2, NEUTRAL)

        elif theme == "winxp":
            # Cascading Windows XP Error dialog trail
            for k in range(3):
                off = (2 - k) * px * 2
                wx = cx - px * 7 - off + int(math.sin(t * 3.2 + k) * px)
                wy = cy - px * 5 - off
                ww, wh = px * 15, px * 10
                c.fill_rect(wx + 3, wy + 3, ww, wh, SHADOW_DARK)
                c.fill_rect(wx, wy, ww, wh, (226, 224, 216))
                c.stroke_rect(wx, wy, ww, wh, XP_BAR, thick=max(2, px // 3))
                c.fill_rect(wx, wy, ww, px * 2 + 2, XP_BAR)
                c.fill_rect(wx + ww - px * 2 - 2, wy + 2, px * 2, px * 2 - 2, RED_ALERT)
                if k == 2:
                    c.fill_circle(wx + px * 3 + 2, wy + px * 5 + 2, px * 2, RED_ALERT)
                    c.draw_text("X", wx + px * 3 + 3, wy + px * 4 + 2, max(1, px // 3), WHITE)
                    c.fill_rect(wx + px * 7, wy + px * 4, px * 6, max(2, px // 2), SHADOW_DARK)
                    c.fill_rect(wx + px * 7, wy + px * 6, px * 5, max(2, px // 2), SHADOW_DARK)

        elif theme == "tetris":
            # Mini Tetris board + falling piece
            bs = max(4, (px * 5) // 4)
            cols_t, rows_t = 8, 9
            bx0 = cx - (cols_t * bs) // 2
            by0 = cy - (rows_t * bs) // 2
            c.fill_rect(bx0 - 3, by0 - 3, cols_t * bs + 6, rows_t * bs + 6, SHADOW_DARK)
            c.stroke_rect(bx0 - 3, by0 - 3, cols_t * bs + 6, rows_t * bs + 6, PERIWINKLE, thick=2)
            stack = [
                (0, 8, TEAL), (1, 8, TEAL), (2, 8, AMBER), (3, 8, AMBER), (5, 8, GREEN), (6, 8, GREEN), (7, 8, HOT_PINK),
                (0, 7, ORANGE), (2, 7, AMBER), (3, 7, AMBER), (6, 7, HOT_PINK), (7, 7, HOT_PINK),
            ]
            for gx, gy, gcol in stack:
                c.fill_rect(bx0 + gx * bs + 1, by0 + gy * bs + 1, bs - 2, bs - 2, gcol)
            fall_y = int((t * 4.5) % 6)
            for dx, dy in ((3, 0), (4, 0), (5, 0), (4, 1)):
                c.fill_rect(bx0 + dx * bs + 1, by0 + (fall_y + dy) * bs + 1, bs - 2, bs - 2, LAVENDER)

        elif theme == "simpsons":
            # Spinning pink-frosted sprinkled donut
            r_out = int(px * 6.8)
            c.fill_circle(cx, cy, r_out, (225, 165, 85))
            c.fill_circle(cx, cy, int(r_out * 0.84), HOT_PINK)
            for i in range(10):
                ang = i * (math.pi * 2 / 10) + t * 2.2
                sr = r_out * 0.58
                sx = cx + int(math.cos(ang) * sr)
                sy = cy + int(math.sin(ang) * sr)
                scol = [AMBER, TEAL, GREEN, WHITE, PERIWINKLE][i % 5]
                c.fill_rect(sx - px // 2, sy - px // 3, px, max(2, px // 2), scol)
            c.fill_circle(cx, cy, int(r_out * 0.30), (16, 42, 68))

        elif theme == "fahrstuhl":
            # Elevator cabin shaking/dropping + live floor counter
            floor = 9 - (int(t * 3.5) % 10)
            jx = int(math.sin(t * 42.0) * (px * 0.6))
            ew, eh = px * 11, px * 13
            ex, ey = cx - ew // 2 + jx, cy - eh // 2
            c.fill_rect(cx - 2 + jx, ey - px * 3, 4, px * 3, PERIWINKLE)
            c.fill_rect(ex, ey, ew, eh, (36, 40, 56))
            c.stroke_rect(ex, ey, ew, eh, AMBER, thick=max(2, px // 2))
            c.fill_rect(ex + px * 2, ey + px * 4, ew - px * 4, eh - px * 5, (70, 82, 108))
            c.fill_rect(cx - 1 + jx, ey + px * 4, 2, eh - px * 5, SHADOW_DARK)
            c.draw_text(str(floor), cx + jx, ey + px, max(1, px // 3), RED_ALERT, bold=True)

        elif theme == "jeannie":
            # Rocking magic genie bottle + rising pink magic smoke
            rock = int(math.sin(t * 4.0) * px)
            c.fill_circle(cx + rock, cy + px * 3, int(px * 4.5), HOT_PINK)
            c.fill_circle(cx + rock, cy + px * 3, int(px * 3.2), AMBER)
            c.fill_rect(cx - px + rock, cy - px * 4, px * 2, px * 4, AMBER)
            c.fill_rect(cx - px * 2 + rock, cy - px * 5, px * 4, px, HOT_PINK)
            for i in range(4):
                p = ((t * 1.4) + i * 0.25) % 1.0
                sx = cx + int(math.sin(t * 4.5 + i * 1.7) * px * 4.5 * p)
                sy = cy - px * 5 - int(p * px * 6)
                c.fill_circle(sx, sy, max(2, int(px * (0.8 + p * 1.4))), LAVENDER if i % 2 else HOT_PINK)

        elif theme == "meow":
            bounce = -int(abs(math.sin(t * 5.5)) * px)
            c.draw_sprite(CAT_SPRITE, CAT_COLORS, cx, cy + bounce, px, mirror=(int(t * 2.5) % 2 == 1))

        elif theme == "umparken":
            # Pixel car being pushed back & forth
            shift = int(math.sin(t * 4.0) * px * 3.0)
            cw, ch = px * 14, px * 5
            cx0, cy0 = cx - cw // 2 + shift, cy
            c.fill_rect(cx0 + px * 3, cy0 - px * 3, px * 8, px * 3, RED_ALERT)
            c.fill_rect(cx0 + px * 4, cy0 - px * 2, px * 6, px * 2, TEAL)
            c.fill_rect(cx0, cy0, cw, ch, RED_ALERT)
            if int(t * 6.0) % 2 == 0:
                c.fill_rect(cx0 - px, cy0 + px, px, px * 2, AMBER)
                c.fill_rect(cx0 + cw, cy0 + px, px, px * 2, AMBER)
            c.fill_circle(cx0 + px * 3, cy0 + ch, int(px * 1.8), NEUTRAL)
            c.fill_circle(cx0 + cw - px * 3, cy0 + ch, int(px * 1.8), NEUTRAL)

        elif theme == "train":
            # Gleis & Bahnsteig-Hintergrund
            rail_y = cy + px * 2
            plat_y = cy + px * 5
            c.fill_rect(cx - px * 15, rail_y, px * 30, max(2, px // 2), PERIWINKLE)
            c.fill_rect(cx - px * 15, plat_y, px * 30, max(2, px // 2), AMBER)

            # Zug-Durchfahrt von links nach rechts
            speed = 24.0
            train_len = px * 26
            cycle = px * 75
            head_x = cx - px * 20 + int((t * speed * px * 0.25) % cycle)
            tail_x = head_x - train_len
            tx0 = max(cx - px * 15, tail_x)
            tx1 = min(cx + px * 15, head_x)
            if tx1 > tx0:
                ty = rail_y - px * 6
                c.fill_rect(tx0, ty, tx1 - tx0, px * 6, RED_ALERT)
                c.fill_rect(tx0, ty + px * 4, tx1 - tx0, px, WHITE)
                for wx in range(tail_x + px * 2, head_x - px * 3, px * 5):
                    if cx - px * 15 <= wx <= cx + px * 13:
                        c.fill_rect(wx, ty + px, px * 3, px * 2, AMBER)
                if cx - px * 15 <= head_x - px * 2 <= cx + px * 14:
                    c.fill_rect(head_x - px * 2, ty + px * 2, px * 2, px * 2, WHITE)

            # Mensch auf dem Bahnsteig (links)
            mx = cx - px * 8
            my = plat_y - px
            # Nachsog erst wenn Zugende (tail_x) am Menschen vorbei ist
            blow = max(0.0, (tail_x - (mx - px * 2)) / max(1.0, float(px)))
            hat_gone = blow > 0.0
            scarf_gone = blow > 2.0
            coat_gone = blow > 4.5
            pants_gone = blow > 7.0

            SKIN = (245, 200, 165)
            COAT_COL = TEAL
            UNDERWEAR = WHITE

            # Beine / Hose / Unterhose
            leg_col = UNDERWEAR if pants_gone else (35, 40, 65)
            c.fill_rect(mx, my - px * 2, px, px * 2, SKIN if pants_gone else leg_col)
            c.fill_rect(mx + px * 2, my - px * 2, px, px * 2, SKIN if pants_gone else leg_col)
            if pants_gone:
                c.fill_rect(mx, my - px * 3, px * 3, px, UNDERWEAR)

            # Torso (Mantel oder Haut)
            c.fill_rect(mx, my - px * 6, px * 3, px * 3, SKIN if coat_gone else COAT_COL)

            # Kopf & Haare
            c.fill_rect(mx, my - px * 8, px * 2, px * 2, SKIN)
            c.fill_rect(mx, my - px * 9, px * 2, px, (90, 55, 30))

            # Hut
            if not hat_gone:
                c.fill_rect(mx - px, my - px * 10, px * 4, px, (35, 35, 45))
                c.fill_rect(mx, my - px * 11, px * 2, px, RED_ALERT)
            else:
                hx = int(mx + blow * px * 1.4)
                hy = int(my - px * 11 - abs(math.sin(blow * 0.4)) * px * 2)
                if hx < cx + px * 14:
                    c.fill_rect(hx, hy, px * 3, px, (35, 35, 45))

            # Schal
            if not scarf_gone:
                c.fill_rect(mx, my - px * 6, px * 2, px, HOT_PINK)
            else:
                sx = int(mx + (blow - 2.0) * px * 1.3)
                if sx < cx + px * 14:
                    c.fill_rect(sx, my - px * 6, px * 3, px, HOT_PINK)

            # Wegfliegender Mantel & Hose
            if coat_gone:
                cx_c = int(mx + (blow - 4.5) * px * 1.2)
                if cx_c < cx + px * 14:
                    c.fill_rect(cx_c, my - px * 5, px * 3, px * 2, COAT_COL)
            if pants_gone:
                px_c = int(mx + (blow - 7.0) * px * 1.1)
                if px_c < cx + px * 14:
                    c.fill_rect(px_c, my - px * 2, px * 2, px * 2, (35, 40, 65))

        elif theme == "timetable":
            # Station clock with sweeping hands
            r = int(px * 6.2)
            c.fill_circle(cx, cy, r, WHITE)
            c.stroke_rect(cx - r, cy - r, r * 2, r * 2, TEAL, thick=2)
            ang = t * 2.8
            for step in range(6):
                hx = cx + int(math.cos(ang) * (r * 0.72) * (step / 5))
                hy = cy + int(math.sin(ang) * (r * 0.72) * (step / 5))
                c.fill_rect(hx - 2, hy - 2, 4, 4, RED_ALERT)

        elif theme == "live":
            # Pulsing ON-AIR microphone & radio waves
            c.fill_rect(cx - px * 2, cy - px * 5, px * 4, px * 7, NEUTRAL)
            c.fill_rect(cx - px, cy + px * 2, px * 2, px * 4, PERIWINKLE)
            c.fill_rect(cx - px * 3, cy + px * 6, px * 6, px, PERIWINKLE)
            for i in range(1, 4):
                if int(t * 5.0 + i) % 2 == 0:
                    c.draw_arc_dots(cx, cy - px * 2, px * (3 + i * 2.5), -0.7, 0.7, RED_ALERT, thick=max(2, px // 2), steps=10)
                    c.draw_arc_dots(cx, cy - px * 2, px * (3 + i * 2.5), math.pi - 0.7, math.pi + 0.7, RED_ALERT, thick=max(2, px // 2), steps=10)

        else:
            # Generic clip: spinning neon Vinyl DJ record + bouncing musical notes
            r = int(px * 6.4)
            c.fill_circle(cx, cy, r, (22, 20, 32))
            ang = t * 4.5
            c.draw_arc_dots(cx, cy, r * 0.78, ang, ang + 1.4, TEAL, thick=max(2, px // 2), steps=10)
            c.draw_arc_dots(cx, cy, r * 0.78, ang + math.pi, ang + math.pi + 1.4, HOT_PINK, thick=max(2, px // 2), steps=10)
            c.fill_circle(cx, cy, int(r * 0.34), AMBER)
            c.fill_circle(cx, cy, max(2, int(r * 0.10)), SHADOW_DARK)
            np = max(2, (px * 2) // 3)
            self._draw_note(cx - px * 11, cy - int(math.sin(t * 5.0) * px * 2), np, GREEN)
            self._draw_note(cx + px * 11, cy + int(math.sin(t * 5.0) * px * 2), np, HOT_PINK)

    def _draw_callout_card(self, x, y, w, h, t):
        c = self.canvas
        freq = 2.6 if self.fast_blink else 1.45
        blink_on = ((t * freq) % 1.0) < 0.62

        fill = BG_CARD_ON if blink_on else BG_CARD_OFF
        border = HOT_PINK if blink_on else scale_col(GREEN, 0.42)
        thick = max(3, min(w, h) // 55) if blink_on else max(1, min(w, h) // 110)
        tk_col = AMBER if blink_on else scale_col(TEAL, 0.38)
        self._draw_card_shell(x, y, w, h, fill, border, thick, tk_col)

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
            self._draw_phone_icon(x + int(w * 0.13), y + h // 2, sc, t, blink_on)

            text_cx = x + int(w * 0.60)
            text_w = int(w * 0.74)
            ls_hero = max(3, min(text_w // 115, h // 42))
            ls_sub = max(3, min(text_w // 115, h // 46))
            c.draw_text("TAKE OFF PHONE", text_cx, y + int(h * 0.22), ls_hero, num_col, bold=True)
            c.draw_text("FOR ANIMATION", text_cx, y + int(h * 0.56), ls_sub, urg_col, bold=True)

    def _draw_offhook_card(self, x, y, w, h, t, keys_map):
        """Dial prompt shown while receiver is off-hook, with prominent ONLY 1 NUMBER! notice."""
        c = self.canvas
        pulse = 0.5 + 0.5 * math.sin(t * 4.0)
        active_slot = int(t * 2.8) % 10
        warn_flash = (int(t * 3.2) % 2) == 0

        fill = blend(BG_DIAL_CARD, TEAL, 0.08 * pulse)
        border = blend(TEAL, GREEN, pulse)
        thick = max(3, min(w, h) // 55)
        self._draw_card_shell(x, y, w, h, fill, border, thick, AMBER)

        digits_str = "1-2-3-4-5-6-7-8-9"
        digit_cols = []
        for idx, ch in enumerate(digits_str):
            if ch == "-":
                digit_cols.append(scale_col(TEAL, 0.65))
            else:
                d_slot = idx // 2
                digit_cols.append(HOT_PINK if d_slot == active_slot else AMBER)

        or0_cols = [NEUTRAL, NEUTRAL, NEUTRAL, HOT_PINK if active_slot == 9 else AMBER]
        safe_w = w - 28

        if self.portrait:
            cx = x + w // 2
            pad_sc = max(1.0, min(w / 215.0, h / 380.0))
            self._draw_dialpad_icon(cx, y + int(h * 0.145), pad_sc, active_slot, keys_map)

            ls_please = fit_scale("PLEASE DIAL", safe_w, max(2, h // 135))
            y_please = y + int(h * 0.305)
            c.draw_text("PLEASE DIAL", cx + 2, y_please + 2, ls_please, SHADOW_DARK, bold=True)
            c.draw_text("PLEASE DIAL", cx, y_please, ls_please, NEUTRAL, bold=True)

            ls_nums = fit_scale(digits_str, w - 22, max(2, h // 150))
            y_nums = y + int(h * 0.395)
            c.draw_text(digits_str, cx + 2, y_nums + 2, ls_nums, SHADOW_DARK, bold=True)
            c.draw_text(digits_str, cx, y_nums, ls_nums, AMBER, bold=True, char_colors=digit_cols)

            ls_or0 = fit_scale("OR 0", safe_w, max(2, h // 135))
            y_or0 = y + int(h * 0.468)
            c.draw_text("OR 0", cx + 2, y_or0 + 2, ls_or0, SHADOW_DARK, bold=True)
            c.draw_text("OR 0", cx, y_or0, ls_or0, AMBER, bold=True, char_colors=or0_cols)

            # High-contrast "ONLY 1 NUMBER!" pill box
            pill_txt = "ONLY 1 NUMBER!"
            ls_pill = fit_scale(pill_txt, safe_w - 24, 3)
            pill_w = min(w - 32, (6 * len(pill_txt) - 1) * ls_pill + 28)
            pill_h = 7 * ls_pill + 18
            pill_x = cx - pill_w // 2
            pill_y = y + int(h * 0.558)
            c.fill_rect(pill_x, pill_y, pill_w, pill_h, BG_CARD_ON if warn_flash else (28, 12, 24))
            c.stroke_rect(pill_x, pill_y, pill_w, pill_h, HOT_PINK if warn_flash else AMBER, thick=2)
            c.draw_text(
                pill_txt,
                cx,
                pill_y + (pill_h - 7 * ls_pill) // 2,
                ls_pill,
                AMBER if warn_flash else WHITE,
                bold=True,
            )

            div_w = int(w * 0.72)
            c.fill_rect(x + (w - div_w) // 2, y + int(h * 0.695), div_w, max(2, h // 180), TEAL)

            ls_for = fit_scale("FOR", safe_w, 3)
            ls_anim = fit_scale("ANIMATIONS", safe_w, 4)
            c.draw_text("FOR", cx, y + int(h * 0.735), ls_for, TEAL, bold=True)
            y_anim = y + int(h * 0.808)
            c.draw_text("ANIMATIONS", cx + 2, y_anim + 2, ls_anim, SHADOW_DARK, bold=True)
            c.draw_text("ANIMATIONS", cx, y_anim, ls_anim, GREEN, bold=True)
        else:
            pad_sc = max(1.0, h / 175.0)
            self._draw_dialpad_icon(x + int(w * 0.15), y + h // 2, pad_sc, active_slot, keys_map)

            text_cx = x + int(w * 0.61)
            text_w = int(w * 0.66)
            ls_p = fit_scale("PLEASE DIAL", text_w, max(2, h // 58))
            ls_n = fit_scale(digits_str, text_w, max(2, h // 58))
            ls_w = fit_scale("ONLY 1 NUMBER!", text_w, max(2, h // 58))
            ls_a = fit_scale("OR 0 FOR ANIMATIONS", text_w, max(2, h // 64))

            c.draw_text("PLEASE DIAL", text_cx, y + int(h * 0.10), ls_p, NEUTRAL, bold=True)
            c.draw_text(digits_str, text_cx, y + int(h * 0.30), ls_n, AMBER, bold=True, char_colors=digit_cols)
            c.draw_text("OR 0 FOR ANIMATIONS", text_cx, y + int(h * 0.52), ls_a, GREEN, bold=True)
            c.draw_text("ONLY 1 NUMBER!", text_cx, y + int(h * 0.74), ls_w, HOT_PINK if warn_flash else AMBER, bold=True)

    def _draw_bad_digit_card(self, x, y, w, h, t, bad_digit, keys_map):
        """Brief notice if caller pressed an unassigned/busy digit."""
        c = self.canvas
        flash = (int(t * 5.0) % 2) == 0
        self._draw_card_shell(x, y, w, h, BG_CARD_ON, RED_ALERT if flash else AMBER, max(3, min(w, h) // 55), AMBER)
        cx = x + w // 2
        safe_w = w - 30
        avail = " ".join(sorted(keys_map.keys())) if keys_map else "0 - 9"

        ls1 = fit_scale(f"DIALED {bad_digit}", safe_w, 5)
        ls2 = fit_scale("NOT AVAILABLE", safe_w, 3)
        ls3 = fit_scale("TRY 1 DIGIT:", safe_w, 3)
        ls4 = fit_scale(avail, safe_w, 3)

        c.draw_text(f"DIALED {bad_digit}", cx, y + int(h * 0.22), ls1, AMBER, bold=True)
        c.draw_text("NOT AVAILABLE", cx, y + int(h * 0.40), ls2, HOT_PINK, bold=True)
        c.draw_text("TRY 1 DIGIT:", cx, y + int(h * 0.60), ls3, TEAL, bold=True)
        c.draw_text(avail, cx, y + int(h * 0.72), ls4, GREEN, bold=True)

    def _draw_active_card(self, x, y, w, h, t, st):
        """Renders YOU SUCCESSFULLY DIALED <N> (if dialed) + the matching clip animation."""
        c = self.canvas
        theme = st.theme
        if theme in THEME_META:
            t1, t2, s1, s2, card_bg, col_a, col_b = THEME_META[theme]
        else:
            t1, t2 = split_clip_title(st.sound)
            s1, s2 = "NOW PLAYING", "LUXERIA 40C3"
            card_bg, col_a, col_b = (26, 12, 38), TEAL, AMBER

        beat_hz = RICKROLL_BPS if theme == "rickroll" else 2.2
        beat_pos = t * beat_hz
        beat_idx = int(beat_pos)
        flash = (beat_pos - beat_idx) < 0.55

        fill = blend(card_bg, col_a if beat_idx % 2 == 0 else col_b, 0.12 if flash else 0.03)
        border = col_b if beat_idx % 2 == 0 else col_a
        thick = max(4, min(w, h) // 50) if flash else max(2, min(w, h) // 75)
        self._draw_card_shell(x, y, w, h, fill, border, thick, TEAL if beat_idx % 2 == 0 else GREEN)

        safe_w = w - 30
        cx = x + w // 2
        has_dial = bool(st.dialed_digit)

        if self.portrait:
            if has_dial:
                # Prominent confirmation pill at top of card: YOU SUCCESSFULLY / DIALED <N>
                ban_w = w - 32
                ban_h = int(h * 0.155)
                ban_x = cx - ban_w // 2
                ban_y = y + int(h * 0.042)
                c.fill_rect(ban_x, ban_y, ban_w, ban_h, (6, 28, 18))
                c.stroke_rect(ban_x, ban_y, ban_w, ban_h, GREEN if flash else TEAL, thick=2)

                line_a = "YOU SUCCESSFULLY"
                line_b = f"DIALED {st.dialed_digit}"
                ls_a = fit_scale(line_a, ban_w - 16, 2)
                ls_b = fit_scale(line_b, ban_w - 16, 4)
                c.draw_text(line_a, cx, ban_y + int(ban_h * 0.15), ls_a, GREEN, bold=True)
                dial_cols = [WHITE] * 7 + [AMBER if flash else HOT_PINK] * len(st.dialed_digit)
                c.draw_text(line_b, cx + 2, ban_y + int(ban_h * 0.44) + 2, ls_b, SHADOW_DARK, bold=True)
                c.draw_text(line_b, cx, ban_y + int(ban_h * 0.44), ls_b, AMBER, bold=True, char_colors=dial_cols)

                stage_cy = y + int(h * 0.365)
                stage_px = max(3, min(w // 48, h // 82))
                y_t1 = y + int(h * 0.545)
                y_t2 = y + int(h * 0.645)
                y_div = y + int(h * 0.742)
                y_s1 = y + int(h * 0.785)
                y_s2 = y + int(h * 0.855)
            else:
                stage_cy = y + int(h * 0.23)
                stage_px = max(3, min(w // 44, h // 72))
                y_t1 = y + int(h * 0.44)
                y_t2 = y + int(h * 0.55)
                y_div = y + int(h * 0.66)
                y_s1 = y + int(h * 0.72)
                y_s2 = y + int(h * 0.80)

            self._draw_theme_stage(theme, cx, stage_cy, stage_px, t)

            ls_t1 = fit_scale(t1, safe_w, 5)
            ls_t2 = fit_scale(t2, safe_w, 5)
            c.draw_text(t1, cx + 3, y_t1 + 3, ls_t1, SHADOW_DARK, bold=True)
            c.draw_text(t1, cx, y_t1, ls_t1, WHITE if flash else col_b, bold=True)

            c.draw_text(t2, cx + 3, y_t2 + 3, ls_t2, SHADOW_DARK, bold=True)
            c.draw_text(t2, cx, y_t2, ls_t2, col_b if beat_idx % 2 == 0 else col_a, bold=True)

            div_w = int(w * 0.74)
            div_x = cx - div_w // 2
            div_h = max(4, h // 120)
            segs = len(PALETTE)
            seg_gap = 3
            seg_w = max(4, (div_w - seg_gap * (segs - 1)) // segs)
            for i in range(segs):
                c.fill_rect(div_x + i * (seg_w + seg_gap), y_div, seg_w, div_h, PALETTE[(i + beat_idx) % segs])

            ls_s1 = fit_scale(s1, safe_w, 3)
            ls_s2 = fit_scale(s2, safe_w, 3)
            c.draw_text(s1, cx, y_s1, ls_s1, TEAL if beat_idx % 2 == 0 else NEUTRAL, bold=True)
            c.draw_text(s2, cx, y_s2, ls_s2, GREEN if beat_idx % 2 == 0 else AMBER, bold=True)
        else:
            stage_px = max(3, min(w // 95, h // 26))
            self._draw_theme_stage(theme, x + int(w * 0.18), y + h // 2, stage_px, t)

            text_cx = x + int(w * 0.63)
            text_w = int(w * 0.65)
            if has_dial:
                dial_line = f"YOU SUCCESSFULLY DIALED {st.dialed_digit}"
                ls_d = fit_scale(dial_line, text_w, 3)
                c.draw_text(dial_line, text_cx, y + int(h * 0.10), ls_d, GREEN, bold=True)
            ls_t1 = fit_scale(t1, text_w, 5)
            ls_t2 = fit_scale(t2, text_w, 5)
            ls_s = fit_scale(f"{s1} * {s2}", text_w, 3)
            c.draw_text(t1, text_cx, y + int(h * 0.28), ls_t1, WHITE, bold=True)
            c.draw_text(t2, text_cx, y + int(h * 0.52), ls_t2, col_b, bold=True)
            c.draw_text(f"{s1} * {s2}", text_cx, y + int(h * 0.78), ls_s, TEAL, bold=True)

    def _draw_bottom_bars(self, x, y, w, h, t, st):
        c = self.canvas
        bars = 14
        gap = max(2, w // 55)
        bw = max(2, (w - gap * (bars - 1)) // bars)
        bar_area_h = int(h * 0.64)
        seg_h = max(3, bar_area_h // 11)
        seg_gap = max(2, seg_h // 2)
        base_y = y + bar_area_h
        is_active = st.mode == "active"

        for i in range(bars):
            if is_active:
                beat_w = t * RICKROLL_BPS * math.pi
                lvl = 0.30 + 0.70 * abs(math.sin(beat_w + i * 0.62) * math.cos(beat_w * 0.5 - i * 0.37))
            else:
                lvl = 0.22 + 0.78 * abs(math.sin(t * 2.6 + i * 0.52) * math.cos(t * 1.15 - i * 0.31))
            bh = max(seg_h, int(bar_area_h * lvl))
            bx = x + i * (bw + gap)
            col = PALETTE[(i + (int(t * 6) if is_active else 0)) % len(PALETTE)]
            cur = 0
            while cur + seg_h <= bh:
                c.fill_rect(bx, base_y - cur - seg_h, bw, seg_h, col)
                cur += seg_h + seg_gap

        if is_active:
            dot = "!" if int(t * 3.8) % 2 == 0 else "*"
            if st.dialed_digit:
                foot = f"{dot} DIALED {st.dialed_digit} * ENJOY {dot}"
                fcol = GREEN
            elif st.theme == "rickroll":
                foot = f"{dot} YOU GOT RICKROLLED {dot}"
                fcol = AMBER
            else:
                foot = f"{dot} ANIMATION ACTIVE {dot}"
                fcol = AMBER
            fs = fit_scale(foot, w, 2)
            c.draw_text(foot, x + w // 2, y + h - 9 * fs, fs, fcol)
        elif st.mode in ("offhook", "bad_digit"):
            dot = "*" if int(t * 3.0) % 2 == 0 else "+"
            foot = f"{dot} ONLY 1 NUMBER (0-9) {dot}"
            fs = fit_scale(foot, w, 2)
            c.draw_text(foot, x + w // 2, y + h - 9 * fs, fs, AMBER)
        else:
            dot = "*" if int(t * 2.5) % 2 == 0 else " "
            fs = max(1, w // 125)
            c.draw_text(f"{dot} LUXERIA - 40C3 {dot}", x + w // 2, y + h - 9 * fs, fs, TEAL)

    def render(self, t, state=None):
        st = state if isinstance(state, DisplayState) else DisplayState()
        c = self.canvas
        w, h = self.w, self.h
        is_active = st.mode == "active"
        is_offhook = st.mode in ("offhook", "bad_digit")

        if is_active:
            c.buf[:] = self.bg_active
        elif is_offhook:
            c.buf[:] = self.bg_offhook
        else:
            c.buf[:] = self.bg_idle

        m = self.margin
        perim = 2 * ((w - m * 2) + (h - m * 2))
        if is_active:
            runners = [HOT_PINK, AMBER, TEAL, GREEN, ORANGE, LAVENDER]
        elif is_offhook:
            runners = [TEAL, GREEN, AMBER, TEAL, GREEN, NEUTRAL]
        else:
            runners = [GREEN, TEAL, HOT_PINK, AMBER]
        r_sz = max(4, min(w, h) // (38 if is_active else 45))
        r_speed = 340.0 if is_active else (240.0 if is_offhook else 180.0)
        for idx, col in enumerate(runners):
            rx, ry = self._point_on_frame(t * r_speed + (idx / len(runners)) * perim)
            c.fill_rect(rx - r_sz, ry - r_sz, r_sz * 2, r_sz * 2, col)

        pad = max(14, min(w, h) // 13)
        strip_speed = 9.0 if is_active else (6.0 if is_offhook else 4.5)
        if self.portrait:
            inner_w = w - pad * 2
            self._draw_40c3_logo(pad, int(h * 0.068), inner_w, int(h * 0.11), t, party=is_active)
            self._draw_color_strip(pad + 4, int(h * 0.232), inner_w - 8, max(5, h // 95), t, speed=strip_speed)

            if is_active:
                self._draw_active_card(pad - 2, int(h * 0.258), inner_w + 4, int(h * 0.474), t, st)
            elif st.mode == "bad_digit":
                self._draw_bad_digit_card(pad - 2, int(h * 0.258), inner_w + 4, int(h * 0.474), t, st.bad_digit, st.keys)
            elif is_offhook:
                self._draw_offhook_card(pad - 2, int(h * 0.258), inner_w + 4, int(h * 0.474), t, st.keys)
            else:
                self._draw_callout_card(pad - 2, int(h * 0.27), inner_w + 4, int(h * 0.45), t)

            self._draw_color_strip(pad + 4, int(h * 0.745), inner_w - 8, max(5, h // 105), -t, speed=strip_speed)
            self._draw_bottom_bars(pad, int(h * 0.785), inner_w, int(h * 0.175), t, st)
        else:
            left_w = int(w * 0.34)
            self._draw_40c3_logo(pad, int(h * 0.14), left_w - pad, int(h * 0.44), t, party=is_active)
            self._draw_color_strip(pad + 4, int(h * 0.80), left_w - pad - 8, max(5, h // 32), t, speed=strip_speed)
            cx0, cy0 = left_w + 10, pad + 6
            cw0, ch0 = w - left_w - pad - 16, h - (pad + 6) * 2
            if is_active:
                self._draw_active_card(cx0, cy0, cw0, ch0, t, st)
            elif st.mode == "bad_digit":
                self._draw_bad_digit_card(cx0, cy0, cw0, ch0, t, st.bad_digit, st.keys)
            elif is_offhook:
                self._draw_offhook_card(cx0, cy0, cw0, ch0, t, st.keys)
            else:
                self._draw_callout_card(cx0, cy0, cw0, ch0, t)

        beam_bg = BG_RICK if is_active else (BG_DIAL if is_offhook else BG_DARK)
        beam_col = HOT_PINK if is_active else (TEAL if is_offhook else GREEN)
        beam_y = int((t * (200.0 if is_active else 120.0)) % (h + 40)) - 20
        if 0 <= beam_y < h:
            c.fill_rect(m, beam_y, w - m * 2, max(1, h // 320), blend(beam_bg, beam_col, 0.28))

        return c.buf


def query_fb_info(fb_dev):
    import fcntl  # only on Linux; the preview works without it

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
    ap.add_argument("--offhook", action="store_true", help="Force off-hook dial screen (for testing)")
    ap.add_argument("--rickroll", action="store_true", help="Force YOU GOT RICKROLLED screen (for testing)")
    ap.add_argument("--test-clip", default="", help="Force clip animation screen (for testing)")
    ap.add_argument("--test-digit", default="", help="Force YOU SUCCESSFULLY DIALED <digit> banner")
    ap.add_argument("--api-url", default="http://127.0.0.1:8080/display", help="Local intercom display status URL")
    ap.add_argument("--api-token", default="", help="Intercom guest/admin token (optional for /display)")
    ap.add_argument("--api-token-file", default="", help="File containing intercom token")
    ap.add_argument("--test-ppm", default="", help="Render a preview PPM file instead of writing to /dev/fb0")
    ap.add_argument("--test-size", default="400x1280", help="Preview size WxH for --test-ppm")
    ap.add_argument("--test-time", type=float, default=0.2, help="Timestamp in seconds for --test-ppm")
    args = ap.parse_args()

    def build_override_state():
        if args.test_clip or args.rickroll:
            snd = args.test_clip or "rickroll"
            return DisplayState(
                mode="active",
                sound=snd,
                theme=classify_sound(snd),
                dialed_digit=args.test_digit,
            )
        if args.offhook:
            return DisplayState(mode="offhook")
        return None

    if args.test_ppm:
        tw, th = (int(v) for v in args.test_size.lower().split("x"))
        rend = Congress40C3Renderer(tw, th, bpp=32, r_off=16, g_off=8, b_off=0, fast_blink=args.fast)
        st = build_override_state() or DisplayState(mode="idle")
        buf = rend.render(args.test_time, state=st)
        write_ppm(args.test_ppm, buf, tw, th)
        print(f"Wrote preview {tw}x{th} ({st.mode}/{st.theme}) to {args.test_ppm}")
        return

    fd, xres, yres, bpp, stride, r_off, g_off, b_off = query_fb_info(args.fb)
    Bpp = bpp // 8
    fb_size = stride * yres
    print(f"40C3 Display active on {args.fb}: {xres}x{yres} @ {bpp}bpp (stride={stride}, rot={args.rotate}°)", flush=True)

    qt = (args.rotate // 90) % 4
    rw, rh = (yres, xres) if (qt % 2 == 1) else (xres, yres)
    rend = Congress40C3Renderer(rw, rh, bpp=bpp, r_off=r_off, g_off=g_off, b_off=b_off, fast_blink=args.fast)

    detector = IntercomDetector(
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
    last_sig = ("idle", "", "")
    anim_t0 = t0

    try:
        while running:
            t_frame = time.monotonic()
            st = build_override_state() or detector.state
            sig = (st.mode, st.sound, st.dialed_digit)
            if sig != last_sig:
                anim_t0 = t_frame
                print(f"Display state: {last_sig} -> {sig} (theme={st.theme})", flush=True)
                last_sig = sig

            t_draw = (t_frame - anim_t0) if st.mode == "active" else (t_frame - t0)
            buf = rend.render(t_draw, state=st)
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
