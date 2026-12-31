"""Sound waves on the displays while the loudspeaker is playing something.

They come out of a loudspeaker, or out of a talking face if it is a voice. Explosions, the timetable
("Fahrplan") and the rickroll get their own animations.
"""
import colorsys
import http.client
import json
import math
import re
import threading
import time
import urllib.parse
import urllib.request

from luxeria.doener import DOENER_SECONDS, DoenerScreen
from luxeria.explosion import EXPLOSION_SECONDS, ExplosionScreen
from luxeria.gfx import scatter
from luxeria.luggage import LUGGAGE_SECONDS, LuggageScreen
from luxeria.staff import STAFF_SECONDS, StaffScreen
from luxeria.timetable import TimetableScreen
from luxeria.umparken import UMPARKEN_SECONDS, UmparkenScreen
from luxeria.unicorns import UnicornScreen
from luxeria.winxp import WINXP_SECONDS, WinXpScreen
from luxeria.wlan_cable import WLAN_SECONDS, WlanCableScreen

try:
    from speaker_secrets import SPEAKER_LINK  # not in git, see speaker_secrets.example.py
except ImportError:
    SPEAKER_LINK = ""

SPEAKER_ENABLED = bool(SPEAKER_LINK)  # False: the displays don't react to the loudspeaker
SPEAKER_POLL = 0.5       # seconds between checks whether something is playing
SPEAKER_TIMEOUT = 3.0    # seconds to wait for an answer
SPEAKER_RETRY = 15.0     # seconds to wait after a failed check, before looking up the token again
SPEAKER_MIN = 4.0        # show the waves at least this long, so short sounds are noticed too
SPEAKER_MAX = 20.0       # and at most this long per sound; some clips run for minutes
SPEAKER_HOLD = 4.0       # keep them this long without news, in case a check is slow
SPEAKER_FADE = 0.4       # seconds to blend in and out

WAVE_SPEED = 16.0        # pixels per second
WAVE_LENGTH = 9.0        # pixels from one wave to the next
VOICES = ("live", "message", "speech")  # shown as a face: live speech, voice messages, typed announcements
# Clips with one of these in their name get the explosion.
EXPLOSION_CLIPS = re.compile("^clip:.*(explo|bomb|boom|nuk|atom|deton|blast)", re.IGNORECASE)
TIMETABLE_SOUNDS = re.compile("fahrplan|^vortrag$", re.IGNORECASE)  # vortrag: announcements of talks
UNICORN_CLIPS = re.compile("^clip:.*(fluffy|unicorn|einhorn)", re.IGNORECASE)
LUGGAGE_CLIPS = re.compile("^clip:.*(gep(ae|ä|a)ck|koffer|luggage)", re.IGNORECASE)
DOENER_CLIPS = re.compile("^clip:.*(d(oe|ö|o)ner|alem|kebab|kebap|allem)", re.IGNORECASE)
STAFF_CLIPS = re.compile("^clip:.*(personal|mangel|staff|lokf(ue|ü|u)hrer)", re.IGNORECASE)
WINXP_CLIPS = re.compile("^clip:.*(windows|win.?xp|xp.?err|bsod|boot.?fehler)", re.IGNORECASE)
WLAN_CLIPS = re.compile("^clip:.*(wlan|wi-?fi)", re.IGNORECASE)
UMPARKEN_CLIPS = re.compile("^clip:.*(umpark|schieben)", re.IGNORECASE)
# Clips that show one of the backgrounds: name of the background -> clips
BACKGROUND_CLIPS = {
    "rickroll": re.compile("^clip:.*rick.?roll", re.IGNORECASE),
    "pippi_langstrumpf": re.compile("^clip:.*pip+i.?langstrumpf", re.IGNORECASE),
    "meow_cat": re.compile("^clip:.*meow", re.IGNORECASE),
    "free_mp3": re.compile("^clip:.*free.?mp3", re.IGNORECASE),
    "i_dream_of_jeannie": re.compile("^clip:.*jeannie", re.IGNORECASE),
    "tetris": re.compile("^clip:.*tetris", re.IGNORECASE),
    "windows_error": re.compile("^clip:windows-xp-error-song", re.IGNORECASE),
    "simpsons": re.compile("^clip:.*simpson", re.IGNORECASE),
    "fahrstuhl": re.compile("^clip:.*fahrstuhl", re.IGNORECASE),
    "oiia": re.compile("^clip:.*oiia", re.IGNORECASE),
    "we_are_number_one": re.compile(r"^clip:.*number.?(one|1(?!\d))", re.IGNORECASE),
    "pikachu_on_acid": re.compile("^clip:.*pikachu.?on.?acid", re.IGNORECASE),
}
LONG_SOUND_MAX = 120.0   # these and the timetable are shown until the sound ends, but at most this long
WAVE_LIVE = (255, 30, 20)  # color while someone speaks live; other sounds get rainbow waves

ICON = ["......##...",
        ".....###...",
        "....####...",
        "########..#",
        "########...",
        "########.##",
        "########...",
        "########..#",
        "....####...",
        ".....###...",
        "......##..."]
ICON_SMALL = ["...#...",
              "..##..#",
              "####.#.",
              "####.##",
              "####.#.",
              "..##..#",
              "...#..."]

# Each face with its mouth closed and open.
FACE = [["...#####...",
         "..#######..",
         "..#.###.#..",
         "..#######..",
         "..#######..",
         "..##...##..",
         "...#####...",
         ".....#.....",
         "..#######..",
         ".#########.",
         "###########"],
        ["...#####...",
         "..#######..",
         "..#.###.#..",
         "..#######..",
         "..##...##..",
         "..##...##..",
         "...#####...",
         ".....#.....",
         "..#######..",
         ".#########.",
         "###########"]]
FACE_SMALL = [[".#####.",
               "#######",
               "#.###.#",
               "#######",
               "#######",
               "##...##",
               ".#####."],
              [".#####.",
               "#######",
               "#.###.#",
               "#######",
               "##...##",
               "##...##",
               ".#####."]]


def playing_sound(info):
    """What the speaker's status says is playing: "live", "clip:<name>", "speech", ... or None."""
    if info.get("talking"):
        return "live"
    playing, sound = info.get("playing"), info.get("sound")
    if playing == "button" and sound:  # the push button; its sound is a clip name or "@fahrplan"
        return sound if sound.startswith("@") else f"clip:{sound}"
    return playing or None


def sound_named(name):
    """The sound for a name typed by hand: "Explosion" means the clip; "live", "@fahrplan" etc. stay as they are."""
    return name if name in VOICES or name.startswith(("@", "clip:")) else f"clip:{name}"


def is_explosion(sound):
    return bool(sound and EXPLOSION_CLIPS.match(sound))


def is_timetable(sound):
    return bool(sound and TIMETABLE_SOUNDS.search(sound))


def is_unicorns(sound):
    return bool(sound and UNICORN_CLIPS.match(sound))


def is_luggage(sound):
    return bool(sound and LUGGAGE_CLIPS.match(sound))


def is_doener(sound):
    return bool(sound and DOENER_CLIPS.match(sound))


def is_staff(sound):
    return bool(sound and STAFF_CLIPS.match(sound))


def is_winxp(sound):
    return bool(sound and WINXP_CLIPS.match(sound))


def is_wlan(sound):
    return bool(sound and WLAN_CLIPS.match(sound))


def is_umparken(sound):
    return bool(sound and UMPARKEN_CLIPS.match(sound))


def background_for(sound):
    """Name of the background to show with this sound, None for most."""
    return next((name for name, clips in BACKGROUND_CLIPS.items() if sound and clips.match(sound)), None)


def show_times(sound):
    """Shortest and longest time to show the animation for this sound."""
    if is_explosion(sound):  # always runs once from start to end, however long the sound is
        return EXPLOSION_SECONDS, EXPLOSION_SECONDS
    if is_luggage(sound):  # to the end of the story
        return LUGGAGE_SECONDS, LONG_SOUND_MAX
    if is_doener(sound):
        return DOENER_SECONDS, LONG_SOUND_MAX
    if is_staff(sound):
        return STAFF_SECONDS, LONG_SOUND_MAX
    if is_winxp(sound):
        return WINXP_SECONDS, LONG_SOUND_MAX
    if is_wlan(sound):
        return WLAN_SECONDS, LONG_SOUND_MAX
    if is_umparken(sound):
        return UMPARKEN_SECONDS, LONG_SOUND_MAX
    if is_timetable(sound) or is_unicorns(sound) or background_for(sound):
        return SPEAKER_MIN, LONG_SOUND_MAX
    return SPEAKER_MIN, SPEAKER_MAX


class SpeakerWatch:
    """Asks the loudspeaker in the background whether it is playing.

    The link leads to https://<speaker>/app/#t=<guest token>; the same token lets us read
    the speaker's status. It is looked up again whenever a check fails, so it may change.
    """

    def __init__(self, link, clock):
        self.link, self.clock = link, clock
        self.sound = None          # what is playing now
        self.since = -1e9          # when that sound was first seen
        # start and end of the animation, the sound and when it began; replaced as a whole
        self.shown = (-1e9, -1e9, None, -1e9)

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        last = None
        while True:
            try:
                for sound in self.sounds():
                    self.update(sound, self.clock())
                    if last != "connected":
                        last = "connected"
                        print("Speaker: connected", flush=True)
                    time.sleep(SPEAKER_POLL)
            except Exception as e:  # whatever goes wrong, the displays just carry on without the waves
                status = f"no status ({type(e).__name__}: {e})"
                if status != last:  # log changes only
                    print(f"Speaker: {status}", flush=True)
                last = status
            time.sleep(SPEAKER_RETRY)

    def sounds(self):
        """Yield what is playing (None = nothing), one check each, over a single connection."""
        # Link shorteners reject Python's default user agent.
        request = urllib.request.Request(self.link, headers={"User-Agent": "Mozilla/5.0 (link check)"})
        with urllib.request.urlopen(request, timeout=SPEAKER_TIMEOUT) as response:
            url = urllib.parse.urlsplit(response.geturl())
        token = re.fullmatch(r"t=([A-Za-z0-9_-]{8,64})", url.fragment)
        if not token:
            raise ValueError("the link has no token")
        kind = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
        connection = kind(url.netloc, timeout=SPEAKER_TIMEOUT)
        try:
            while True:
                connection.request("GET", urllib.parse.urljoin(url.path, ".."), headers={"X-Token": token[1]})
                answer = connection.getresponse()
                body = answer.read()
                if answer.status != 200:
                    raise ValueError(f"HTTP {answer.status}")
                info = json.loads(body)
                yield playing_sound(info)
        finally:
            connection.close()

    def update(self, sound, now):
        """Take note of what is playing at `now`."""
        if self.since > now:  # the clock was set back
            self.sound, self.since, self.shown = None, -1e9, (-1e9, -1e9, None, -1e9)
        start, end, last, began = self.shown
        changed = bool(sound and sound != self.sound)
        if changed:
            self.since = now
        self.sound = sound
        shortest, longest = show_times(sound or last)
        least = self.since + shortest
        if sound:
            new_end = min(self.since + longest, max(least, now + SPEAKER_HOLD))
            if (now >= end + SPEAKER_FADE and new_end > now) or (changed and is_explosion(sound)):
                start = now  # blend in freshly (and let explosions immediately cut off any running video)
            self.shown = (start, new_end, sound, self.since)
        else:
            self.shown = (start, min(end, max(least, now)), last, began)

    def strength(self, t):
        """How much of the waves to show, 0-1."""
        start, end, *_ = self.shown
        return max(0.0, min(1.0, (t - start) / SPEAKER_FADE, 1 - (t - end) / SPEAKER_FADE))


class SpeakerScreen:
    """A loudspeaker or a talking face with waves running outwards; two of them on the round display."""

    def __init__(self, rows, cols, ring):
        small = rows < len(ICON) + 2
        icon, faces = (ICON_SMALL, FACE_SMALL) if small else (ICON, FACE)
        width = len(icon[0])
        centers = [cols // 4, cols // 4 + cols // 2] if ring else [cols // 2]
        middle = (rows - 1) / 2

        self.explosion = ExplosionScreen(rows, cols, ring)
        self.timetable = TimetableScreen(rows, cols, ring)
        self.unicorns = UnicornScreen(rows, cols, ring)
        self.luggage = LuggageScreen(rows, cols, ring)
        self.doener = DoenerScreen(rows, cols, ring)
        self.staff = StaffScreen(rows, cols, ring)
        self.winxp = WinXpScreen(rows, cols, ring)
        self.wlan_cable = WlanCableScreen(rows, cols, ring)
        self.umparken = UmparkenScreen(rows, cols, ring)

        def pixels(shape):
            return [((rows - len(shape)) // 2 + y, (center - width // 2 + x) % cols)
                    for center in centers for y, line in enumerate(shape) for x, c in enumerate(line) if c == "#"]

        self.icon, self.faces = pixels(icon), [pixels(face) for face in faces]

        def distance(x, y):
            across = (abs(x - center) for center in centers)
            return math.hypot(min(min(dx, cols - dx) if ring else dx for dx in across), y - middle)

        # Distance from the speaker in half pixels, so each frame needs only one color per step.
        self.steps = [[round(2 * distance(x, y)) for x in range(cols)] for y in range(rows)]
        self.quiet = width / 2 + 1  # kept dark around the icon
        self.far = max(map(max, self.steps))

    def render(self, t, sound, began):
        if is_explosion(sound):
            return self.explosion.render(max(0.0, t - began))
        if is_timetable(sound):
            return self.timetable.render(t, max(0.0, t - began))
        if is_luggage(sound):
            return self.luggage.render(max(0.0, t - began))
        if is_doener(sound):
            return self.doener.render(max(0.0, t - began))
        if is_staff(sound):
            return self.staff.render(max(0.0, t - began))
        if is_winxp(sound):
            return self.winxp.render(max(0.0, t - began))
        if is_wlan(sound):
            return self.wlan_cable.render(max(0.0, t - began))
        if is_umparken(sound):
            return self.umparken.render(max(0.0, t - began))
        if is_unicorns(sound):
            return self.unicorns.render(max(0.0, t - began))
        colors = []
        for step in range(self.far + 1):
            distance = step / 2
            wave = 0.5 + 0.5 * math.cos(2 * math.pi * (distance - t * WAVE_SPEED) / WAVE_LENGTH)
            level = wave ** 3 * max(0.0, min(1.0, (distance - self.quiet) / 2)) * (1 - 0.5 * step / self.far)
            color = WAVE_LIVE if sound == "live" else [255 * c for c in colorsys.hsv_to_rgb((distance / 40 - t * 0.15) % 1, 1, 1)]
            colors.append(tuple(int(c * level) for c in color))
        frame = [[colors[step] for step in row] for row in self.steps]
        # The mouth opens and closes irregularly, up to 6 times a second.
        icon = self.faces[scatter(0, 0, math.floor(t * 6)) < 0.55] if sound in VOICES else self.icon
        for y, x in icon:
            frame[y][x] = (230, 230, 230)
        return frame
