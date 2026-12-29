"""Live picture of a camera that streams raw RGB frames in the size of the square display."""
import threading
import time
import urllib.request

WIDTH, HEIGHT = 48, 24
FRAME_BYTES = WIDTH * HEIGHT * 3
TIMEOUT = 3.0            # seconds without data until the connection counts as lost
RETRY = 3.0              # seconds between attempts to connect
IDLE = 5.0               # disconnect after nobody asked for this long
FRESH = 2.0              # a picture older than this means the camera is gone
BLACK = 10               # a picture whose light parts are darker than this counts as no picture
GAIN_MAX = 4.0           # dark pictures are brightened at most this much
TARGET = 235             # brightness the light parts of the picture are brought to
GAMMA = 0.8              # below 1 also lifts the dark parts


class Camera:
    """Reads the stream in the background, but only while someone asks for it."""

    def __init__(self, url):
        self.url = url
        self.picture, self.received = bytes(FRAME_BYTES), -FRESH
        self.asked, self.running = 0.0, False
        self.gain = 1.0
        self.status = None

    def ready(self):
        """Whether self.picture (brightened RGB bytes) is a recent one."""
        now = time.monotonic()
        self.asked = now
        if not self.running:
            self.running = True
            threading.Thread(target=self._run, daemon=True).start()
        return now - self.received < FRESH

    def _log(self, status):
        if status != self.status:
            self.status = status
            print(f"Camera: {status}", flush=True)

    def _wanted(self):
        return time.monotonic() - self.asked < IDLE

    def _run(self):
        try:
            while self._wanted():
                try:
                    self._read_stream()
                except Exception as e:  # only the kind of error: the address contains the key
                    self._log(f"no picture ({type(e).__name__})")
                if self._wanted():
                    time.sleep(RETRY)
        finally:
            self.running = False

    def _read_stream(self):
        with urllib.request.urlopen(self.url, timeout=TIMEOUT) as stream:
            if stream.headers.get_content_type() != "application/octet-stream":
                raise ValueError("not a raw stream")
            while self._wanted():
                data = stream.read(FRAME_BYTES)
                if len(data) < FRAME_BYTES:
                    raise EOFError
                light = sorted(data)[int(FRAME_BYTES * 0.98)]
                if light < BLACK:
                    if time.monotonic() - self.received >= FRESH:
                        self._log("sends only black pictures")
                    continue
                self.picture, self.received = self._brighten(data, light), time.monotonic()
                self._log("connected")

    def _brighten(self, data, light):
        gain = min(GAIN_MAX, max(1.0, TARGET / light))
        self.gain += (gain - self.gain) * 0.1  # slowly, so the picture doesn't flicker
        return data.translate(bytes(min(255, int(255 * min(1.0, v * self.gain / 255) ** GAMMA)) for v in range(256)))
