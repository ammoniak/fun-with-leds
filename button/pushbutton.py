"""Pushbutton for 3cDinDong (ESP32-C3) with inviting 65-LED RGB attract mode on D10.

Hardware:
  - Button:    GPIO 3  (D1, active LOW, internal pull-up)
  - LED:       GPIO 2  (D0, PWM breathing button LED)
  - RGB Strip: GPIO 10 (D10, 65x WS2812B / NeoPixel around button)

Actions:
  - Short press (< 2 s):  GET http://<speaker>/button?press=short -> fuse + explosion FX
  - Long press (>= 2 s):  GET http://<speaker>/button?press=long  -> green celebration FX
  The speaker decides which sound belongs to which press.

Rules:
  - Plain HTTP with the token in the X-Token header: encryption took this chip 3-6 s per press
  - Exactly one request per press. Connecting is retried, but a request that was sent never is
"""

import gc
import machine
import neopixel
import network
import socket
import time
import urandom

from button_secrets import BUTTON_TOKEN  # not in git, see button_secrets.example.py


# --- Configuration ---
# Change for every event: the Wi-Fi networks and the address of the speaker.
WIFI_NETWORKS = (
    # name, password, how long to try before moving on (ms); in a crowded band a scan often misses it
    ("40C3-legacy", None, 60000),
    ("40C3-open", None, 10000),
)
RUN_TX_POWER = 15.0
PRESS_WIFI_WAIT_MS = 6000  # If Wi-Fi is down, a press waits this long for it, then shows red

HOST = "c3dingdong.krokodilbirne.work"
FALLBACK_IP = "151.218.14.74"
PORT = 80

LONG_MIN_MS = 2000    # held this long = long press, which fires right away
SHORT_ENDPOINT = "/button?press=short"
LONG_ENDPOINT = "/button?press=long"
FUSE_TOTAL_MS = 5000  # burning fuse from the request until the blast; match it to the bang in the clip

# The speaker refuses (429) further sounds for a while. Presses are always sent anyway, this is only
# for the countdown when it doesn't say how long: 6 s of sound plus a pause of 10 s.
PAUSE_MS = 16000
PAUSE_UNKNOWN_MS = 10000  # when someone else's sound is the reason

LED_PIN = 2
BUTTON_PIN = 3
RGB_PIN = 10         # D10 on XIAO ESP32-C3
NUM_LEDS = 65        # 65 LEDs around the button

DEBOUNCE_MS = 12
CHARGE_SHOW_MS = 180 # Start showing charge bar only when held > 180ms
COOLDOWN_MS = 280
REQUEST_TIMEOUT = 10
CONNECT_TIMEOUT = 1.5      # Seconds per attempt; a new attempt beats waiting for a lost packet to be resent
PRESS_CONNECT_MS = 10000   # A press keeps trying to connect this long; nothing has been sent yet, so it's safe
WIFI_KEEPALIVE_MS = 45000  # 2-way mini DNS keep-alive every 45s (minimal airtime)
KA_TIMEOUT_MS = 2500       # Non-blocking reply window for keep-alive probe
KA_MAX_MISSED = 5          # Rejoin after this many missed in a row; single packets often get lost


def _build_req(endpoint):
    return "GET {} HTTP/1.1\r\nHost: {}\r\nX-Token: {}\r\nConnection: close\r\n\r\n".format(
        endpoint, HOST, BUTTON_TOKEN).encode()

REQ_SHORT = _build_req(SHORT_ENDPOINT)
REQ_LONG = _build_req(LONG_ENDPOINT)

# Cached resolved (ip, port) so button press skips DNS lookup latency
cached_addr = (FALLBACK_IP, PORT)

# Minimal DNS query for 2-way Wi-Fi keep-alive (never touches the horn server)
_DNS_QUERY_BODY = (
    b"\x01\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    + b"".join(bytes((len(part),)) + part.encode() for part in HOST.split(".")) + b"\x00\x00\x01\x00\x01"
)

# Reusable non-blocking UDP socket for 2-way Wi-Fi keep-alive
_ka_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
_ka_sock.setblocking(False)
ka_waiting = False
ka_deadline = 0
ka_txid = 1
ka_missed = 0

join_started = None  # when we began joining the current network, None while connected
join_index = 0       # which of WIFI_NETWORKS

# Inviting curated color palette (classic arcade red, neon pink, warm gold, cyber cyan, vivid violet)
PALETTE = (
    (255, 24, 16),   # Inviting Arcade Red
    (255, 16, 120),  # Neon Magenta
    (255, 130, 0),   # Warm Gold / Amber
    (0, 210, 255),   # Electric Cyan
    (155, 20, 255),  # Vivid Violet
)

# 64-step organic heartbeat/breathing curve (0..255): gentle swell + subtle double-beat
BREATH_LUT = (
    26, 28, 32, 39, 48, 60, 76, 95,
    118, 144, 172, 198, 222, 240, 250, 255,
    248, 232, 208, 180, 152, 128, 112, 106,
    110, 124, 146, 172, 196, 212, 218, 212,
    196, 174, 148, 124, 102, 84, 69, 57,
    47, 40, 35, 31, 29, 27, 26, 26,
    26, 26, 26, 26, 26, 26, 26, 26,
    26, 26, 26, 26, 26, 26, 26, 26,
)

# Smooth quadratic comet tail intensities (head -> tail)
COMET_TAIL = (195, 130, 82, 46, 24, 11, 4)

led_pwm = machine.PWM(machine.Pin(LED_PIN), freq=1000)
button = machine.Pin(BUTTON_PIN, machine.Pin.IN, machine.Pin.PULL_UP)
np = neopixel.NeoPixel(machine.Pin(RGB_PIN, machine.Pin.OUT), NUM_LEDS)
wlan = network.WLAN(network.STA_IF)
anim_frame = 0

pause_until = None      # when the speaker should accept our next sound
countdown_until = None  # end of the orange countdown, None if it isn't shown
countdown_ms = 1        # its full length


def set_btn_led(level_255):
    """Set built-in button LED brightness (0..255) with gamma-like feel."""
    if level_255 <= 0:
        led_pwm.duty_u16(0)
    elif level_255 >= 255:
        led_pwm.duty_u16(65535)
    else:
        led_pwm.duty_u16((level_255 * level_255) & 0xFFFF)


def clamp255(v):
    return 255 if v > 255 else (0 if v < 0 else v)


def wheel(pos, brightness=110):
    pos &= 255
    if pos < 85:
        r, g, b = 255 - pos * 3, pos * 3, 0
    elif pos < 170:
        pos -= 85
        r, g, b = 0, 255 - pos * 3, pos * 3
    else:
        pos -= 170
        r, g, b = pos * 3, 0, 255 - pos * 3
    return (r * brightness) >> 8, (g * brightness) >> 8, (b * brightness) >> 8


def rgb_fill(r, g, b):
    np.fill((r, g, b))
    np.write()


def palette_color(phase):
    """Smoothly interpolate across PALETTE (phase in 0..len(PALETTE)*256-1)."""
    n = len(PALETTE)
    idx = (phase >> 8) % n
    nxt = (idx + 1) % n
    frac = phase & 255
    inv = 255 - frac
    c1 = PALETTE[idx]
    c2 = PALETTE[nxt]
    return (
        (c1[0] * inv + c2[0] * frac) >> 8,
        (c1[1] * inv + c2[1] * frac) >> 8,
        (c1[2] * inv + c2[2] * frac) >> 8,
    )


def attract_step():
    """Playful, alive 'PRESS ME!' attract animation on 65-LED ring + button LED."""
    global anim_frame
    f = anim_frame
    anim_frame = (anim_frame + 1) & 0xFFFFFF

    # 1. Slow curated color shift (~4s per palette color) + organic heartbeat breath
    br, bg, bb = palette_color(f * 2)
    breath = BREATH_LUT[(f // 2) & 63]  # ~3.8s heartbeat cycle
    base_scale = 14 + ((breath * 46) >> 8)  # 14..60
    r0 = (br * base_scale) >> 8
    g0 = (bg * base_scale) >> 8
    b0 = (bb * base_scale) >> 8

    # Sync built-in button cap LED with the heartbeat
    btn_lvl = 45 + ((breath * 210) >> 8)

    # 2. Fill base with subtle spatial ripple around the ring
    for i in range(NUM_LEDS):
        w = BREATH_LUT[(i * 2 + f) & 63]
        boost = 200 + ((w * 70) >> 8)
        np[i] = (
            (r0 * boost) >> 8,
            (g0 * boost) >> 8,
            (b0 * boost) >> 8,
        )

    # 3. Dual orbiting bright comets drawing attention around the button rim
    head1 = f % NUM_LEDS
    head2 = (head1 + (NUM_LEDS // 2)) % NUM_LEDS
    cr = 180 + (br >> 2)
    cg = 165 + (bg >> 2)
    cb = 145 + (bb >> 2)
    for t, intensity in enumerate(COMET_TAIL):
        ar = (cr * intensity) >> 8
        ag = (cg * intensity) >> 8
        ab = (cb * intensity) >> 8
        for head in (head1, head2):
            idx = (head - t) % NUM_LEDS
            pr, pg, pb = np[idx]
            np[idx] = (clamp255(pr + ar), clamp255(pg + ag), clamp255(pb + ab))

    # 4. Every ~5.5s, fire a crisp golden-white 'Beckon Glint' sweep
    glint_cycle = f % 180
    if glint_cycle < 34:
        g_head = (glint_cycle * 2) % NUM_LEDS
        for t in range(5):
            idx = (g_head - t) % NUM_LEDS
            val = 210 - t * 42
            pr, pg, pb = np[idx]
            np[idx] = (
                clamp255(pr + val),
                clamp255(pg + ((val * 220) >> 8)),
                clamp255(pb + ((val * 150) >> 8)),
            )
        btn_lvl = 255

    # 5. Subtle rare micro-sparkle
    if (f & 3) == 0:
        sp = urandom.getrandbits(7) % NUM_LEDS
        pr, pg, pb = np[sp]
        np[sp] = (clamp255(pr + 140), clamp255(pg + 135), clamp255(pb + 120))

    set_btn_led(btn_lvl)
    np.write()


def render_hold_bar(held_ms):
    """Cyan bar filling up while holding; full means long press."""
    progress = ((held_ms - CHARGE_SHOW_MS) * 256) // (LONG_MIN_MS - CHARGE_SHOW_MS)
    lit = (progress * NUM_LEDS) >> 8
    for i in range(NUM_LEDS):
        if i < lit:
            np[i] = (0, 30, 36)
        elif i == lit:
            np[i] = (120, 160, 160)
        else:
            np[i] = (2, 4, 6)
    np.write()
    set_btn_led(100 + (progress >> 1))


# While a request is under way the ring has to stay dim: with all LEDs bright the board loses about a
# third of its Wi-Fi packets (measured), otherwise 3-10%. Once the answer is there, anything goes.

def press_launch_fx():
    """Instant cyan flash (no blocking delay before HTTPS)."""
    set_btn_led(255)
    rgb_fill(5, 26, 32)


def explosion_launch_fx():
    """Instant hot orange flash (no blocking delay before HTTPS)."""
    set_btn_led(255)
    rgb_fill(41, 16, 2)


def celebrate_fx():
    """Rewarding celebration fireworks on HTTP 200 (normal button trigger)."""
    set_btn_led(255)
    rgb_fill(0, 130, 20)
    time.sleep_ms(220)
    set_btn_led(80)
    rgb_fill(0, 50, 10)
    time.sleep_ms(90)
    set_btn_led(255)
    rgb_fill(0, 140, 25)
    time.sleep_ms(220)

    for step in range(48):
        offset = (step * 14) & 255
        for i in range(NUM_LEDS):
            np[i] = wheel((i * 256) // NUM_LEDS + offset, brightness=95)
        for _ in range(5):
            sp = urandom.getrandbits(7) % NUM_LEDS
            np[sp] = (190, 190, 180)
        np.write()
        set_btn_led(255 if (step & 2) == 0 else 90)
        time.sleep_ms(32)


def fuse_step(elapsed):
    """One frame of the sizzling fuse burning around all LEDs, `elapsed` ms after it was lit."""
    head = (elapsed * NUM_LEDS) // FUSE_TOTAL_MS
    if head >= NUM_LEDS:
        head = NUM_LEDS - 1

    rem = FUSE_TOTAL_MS - elapsed
    # Tension warning glow on remaining fuse in final 2 seconds
    if rem < 2000:
        warn_r = 28 + ((2000 - rem) * 35) // 2000
        unburned = (warn_r, 4, 0)
    else:
        unburned = (16, 5, 0)

    for i in range(NUM_LEDS):
        if i > head:
            np[i] = unburned
        elif i == head:
            fl = urandom.getrandbits(6)  # 0..63 sizzling spark
            np[i] = (clamp255(205 + (fl >> 1)), clamp255(145 + fl), 25 + (fl >> 1))
        else:
            d = head - i
            if d == 1:
                fl = urandom.getrandbits(5)
                np[i] = (185 + fl, 65 + fl, 4)
            elif d == 2:
                np[i] = (130, 30, 0)
            elif d == 3:
                np[i] = (75, 11, 0)
            elif d == 4:
                np[i] = (34, 4, 0)
            elif d == 5:
                np[i] = (12, 0, 0)
            else:
                np[i] = (0, 0, 0)

    # Occasional flying spark jumping 1..4 LEDs behind the burning head
    if (urandom.getrandbits(2) == 0) and head >= 2:
        spark_pos = head - 1 - (urandom.getrandbits(2) % min(4, head))
        np[spark_pos] = (230, 170, 35)

    np.write()

    # Accelerating countdown pulse on built-in button LED (590ms -> 90ms)
    period = 90 + (rem * 500) // FUSE_TOTAL_MS
    set_btn_led(255 if (elapsed % period) < (period // 2) else 35)


def explosion_fx(trigger_start_ms):
    """Let the fuse burn down, then blast."""
    # 1. Burning fuse countdown
    while True:
        elapsed = time.ticks_diff(time.ticks_ms(), trigger_start_ms)
        if elapsed >= FUSE_TOTAL_MS:
            break
        fuse_step(elapsed)
        time.sleep_ms(28)

    # 2. Detonation flash!
    set_btn_led(255)
    rgb_fill(195, 175, 120)
    time.sleep_ms(95)
    rgb_fill(210, 95, 10)
    time.sleep_ms(110)
    set_btn_led(60)
    rgb_fill(175, 35, 0)
    time.sleep_ms(80)
    set_btn_led(255)
    rgb_fill(195, 130, 40)
    time.sleep_ms(90)

    # 3. Crackling fire & fading glowing embers (~1.8s)
    for step in range(52):
        heat = 255 - (step * 240) // 52
        for i in range(NUM_LEDS):
            flicker = urandom.getrandbits(6)
            val = (heat * (140 + flicker)) >> 8
            r = (val * 170) >> 8
            g = (val * val * 75) >> 16
            b = (val * val * 10) >> 16 if val > 180 else 0
            np[i] = (clamp255(r), clamp255(g), clamp255(b))
        if step < 26:
            for _ in range(4):
                sp = urandom.getrandbits(7) % NUM_LEDS
                np[sp] = (210, 160, 40)
        np.write()
        set_btn_led(heat if (step & 1) == 0 else (heat >> 1))
        time.sleep_ms(34)


def pause_left():
    """Milliseconds until the speaker should accept another sound, as far as we know."""
    global pause_until
    if pause_until is None:
        return 0
    left = time.ticks_diff(pause_until, time.ticks_ms())
    if left <= 0:
        pause_until = None
        return 0
    return left


def start_countdown(answer):
    """Show how long the speaker will refuse sounds, after it has refused one."""
    global countdown_until, countdown_ms
    left = pause_left() or PAUSE_UNKNOWN_MS
    for line in answer.lower().split("\r\n"):
        if line.startswith("retry-after:"):
            try:
                left = int(line.split(":")[1]) * 1000
            except ValueError:
                pass
    countdown_ms = max(1, min(left, 60000))
    countdown_until = time.ticks_add(time.ticks_ms(), countdown_ms)


def countdown_step():
    """One frame of the orange ring running down; returns False when it is not (or no longer) shown."""
    global countdown_until
    if countdown_until is None:
        return False
    left = time.ticks_diff(countdown_until, time.ticks_ms())
    if left <= 0:
        countdown_until = None
        pulse_color(0, 110, 20, times=1, period_ms=300)  # ready again
        return False
    lit = left * NUM_LEDS * 256 // countdown_ms  # in 1/256 LEDs, so the end fades instead of jumping
    for i in range(NUM_LEDS):
        level = min(256, max(0, lit - i * 256))
        np[i] = ((66 * level) >> 8, (23 * level) >> 8, 0)
    np.write()
    set_btn_led(40)
    return True


def pulse_color(r, g, b, times=3, period_ms=280):
    """Smooth friendly pulse in a status color (orange=busy, red=error)."""
    steps = 12
    dt = period_ms // (steps * 2)
    for _ in range(times):
        for s in range(1, steps + 1):
            rgb_fill((r * s) // steps, (g * s) // steps, (b * s) // steps)
            set_btn_led((255 * s) // steps)
            time.sleep_ms(dt)
        for s in range(steps - 1, -1, -1):
            rgb_fill((r * s) // steps, (g * s) // steps, (b * s) // steps)
            set_btn_led((255 * s) // steps)
            time.sleep_ms(dt)


def resolve_host():
    """Look up the server's address; keeps the last one (at first FALLBACK_IP) if that fails."""
    global cached_addr
    try:
        cached_addr = socket.getaddrinfo(HOST, PORT)[0][-1]
        print("DNS cached:", cached_addr[0])
    except Exception as dns_err:
        print("DNS failed, still using", cached_addr[0], dns_err)


def set_wifi_pm(high_perf=False):
    """Middle ground: PM_PERFORMANCE (MIN_MODEM) while idle, PM_NONE during press."""
    try:
        mode = wlan.PM_NONE if high_perf else getattr(wlan, "PM_PERFORMANCE", wlan.PM_NONE)
        wlan.config(pm=mode, txpower=RUN_TX_POWER)
    except Exception:
        pass


def send_keepalive_probe():
    """Send one tiny 2-way UDP DNS probe (minimal airtime, zero horn traffic)."""
    global ka_waiting, ka_deadline, ka_txid
    if not wlan.isconnected():
        ka_waiting = False
        return
    # Drain any stale packets
    for _ in range(4):
        try:
            _ka_sock.recv(64)
        except Exception:
            break
    try:
        dns_ip = wlan.ifconfig()[3]
        if not dns_ip or dns_ip == "0.0.0.0":
            dns_ip = wlan.ifconfig()[2]
        ka_txid = (ka_txid + 1) & 0xFFFF
        pkt = bytes((ka_txid >> 8, ka_txid & 0xFF)) + _DNS_QUERY_BODY
        _ka_sock.sendto(pkt, (dns_ip, 53))
        ka_waiting = True
        ka_deadline = time.ticks_add(time.ticks_ms(), KA_TIMEOUT_MS)
    except Exception:
        ka_waiting = False
    gc.collect()


def poll_keepalive_reply():
    """Non-blocking check for keep-alive reply; proactively reconnects on silent drop."""
    global ka_waiting, ka_missed
    if not ka_waiting:
        return
    try:
        resp = _ka_sock.recv(64)
        if resp and len(resp) >= 12:
            ka_waiting = False
            ka_missed = 0
            return
    except Exception:
        pass
    if time.ticks_diff(time.ticks_ms(), ka_deadline) >= 0:
        ka_waiting = False
        ka_missed += 1
        print("Keep-alive missed:", ka_missed)
        if ka_missed >= KA_MAX_MISSED:
            ka_missed = 0
            print("Silent Wi-Fi drop detected -> reconnecting")
            wifi_tick(rejoin=True)


def wifi_tick(rejoin=False):
    """Keep the Wi-Fi joined; returns whether it is connected. Blocks only for the DNS lookup after joining."""
    global join_started, join_index
    if wlan.isconnected() and not rejoin:
        if join_started is not None:
            print("Wi-Fi connected after", time.ticks_diff(time.ticks_ms(), join_started), "ms:", wlan.ifconfig()[0])
            join_started = None
            set_wifi_pm(high_perf=False)
            resolve_host()  # may take a moment, but then the first press already goes to the right address
        return True
    now = time.ticks_ms()
    if rejoin or join_started is None or time.ticks_diff(now, join_started) > WIFI_NETWORKS[join_index][2]:
        if join_started is not None:
            join_index = (join_index + 1) % len(WIFI_NETWORKS)
        ssid, password, _ = WIFI_NETWORKS[join_index]
        print("Wi-Fi joining", ssid)
        try:
            if not wlan.active():
                network.country("DE")
                wlan.active(True)
            set_wifi_pm(high_perf=True)
            wlan.disconnect()
            wlan.connect(ssid, password)  # the chip itself keeps retrying from here on
        except Exception as err:
            print("Wi-Fi error:", repr(err))
        join_started = now
    return False


def send_once(req_bytes, on_sent=None, while_waiting=None):
    """Connect, send exactly one request and return (status_code, answer) once the status arrives."""
    start = time.ticks_ms()
    while True:
        sock = socket.socket()
        try:
            sock.settimeout(CONNECT_TIMEOUT)
            sock.connect(cached_addr)
            break
        except Exception as err:
            sock.close()
            print("Connection failed:", repr(err))
            if time.ticks_diff(time.ticks_ms(), start) > PRESS_CONNECT_MS or not wlan.isconnected():
                resolve_host()
                return None, "no connection"
    data = b""
    try:
        sock.write(req_bytes)
        sent = time.ticks_ms()
        print("Connected after", time.ticks_diff(sent, start), "ms")
        if on_sent:
            on_sent(sent)
        sock.setblocking(False)
        while b"\r\n" not in data:
            chunk = sock.read(256)
            if chunk:
                data += chunk
            elif chunk is not None:
                raise OSError("closed without an answer")
            elif time.ticks_diff(time.ticks_ms(), sent) > REQUEST_TIMEOUT * 1000:
                raise OSError("no answer")
            else:
                if while_waiting:
                    while_waiting()
                time.sleep_ms(10)
        print("Answer after", time.ticks_diff(time.ticks_ms(), sent), "ms")
        code = int(data.split(b" ", 2)[1])
        if code == 429:  # the rest may say how long to wait; it normally arrives together with the status
            for _ in range(20):
                data += sock.read(512) or b""
                time.sleep_ms(10)
        # Not decode(): the last read may end in the middle of an umlaut.
        return code, "".join(chr(b) if b < 128 else "?" for b in data)
    except Exception as err:
        print("Request failed:", repr(err))
        return None, str(err)
    finally:
        sock.close()
        gc.collect()


def trigger_action(mode):
    """Send the request for 'short' or 'long' and play the matching effect."""
    global pause_until, countdown_until
    countdown_until = None
    fuse_lit = [time.ticks_ms()]
    while_waiting = None

    def on_sent(now):
        fuse_lit[0] = now

    if mode == "short" and pause_left():
        req_bytes = REQ_SHORT  # probably refused, so don't light the fuse before we know
        set_btn_led(255)
        rgb_fill(37, 13, 0)
    elif mode == "short":
        req_bytes = REQ_SHORT
        explosion_launch_fx()

        def while_waiting():
            fuse_step(min(time.ticks_diff(time.ticks_ms(), fuse_lit[0]), FUSE_TOTAL_MS - 1))
    else:
        req_bytes = REQ_LONG
        press_launch_fx()

    wait_start = time.ticks_ms()
    while not wifi_tick() and time.ticks_diff(time.ticks_ms(), wait_start) < PRESS_WIFI_WAIT_MS:
        time.sleep_ms(20)
    if not wlan.isconnected():
        print("No Wi-Fi")
        pulse_color(110, 0, 0, times=4, period_ms=220)
        return False

    # Full RF wake only for the request, then back to idle MIN_MODEM
    set_wifi_pm(high_perf=True)
    code, body = send_once(req_bytes, on_sent, while_waiting)
    set_wifi_pm(high_perf=False)
    print("GET", mode, "->", code, body[:400])

    if code == 200:
        pause_until = time.ticks_add(time.ticks_ms(), PAUSE_MS)
        if mode == "short":
            explosion_fx(fuse_lit[0])
        else:
            celebrate_fx()
        return True
    elif code == 429:
        start_countdown(body)
    elif code in (409, 503):
        pulse_color(120, 65, 0, times=3, period_ms=360)
    elif code in (400, 401, 403, 404):
        pulse_color(120, 0, 0, times=3, period_ms=420)
    else:
        pulse_color(120, 0, 0, times=5, period_ms=180)

    return False


def handle_button_press():
    """Measure how long the button is held; fire once per press."""
    press_start = time.ticks_ms()
    while button.value() == 0:
        held_ms = time.ticks_diff(time.ticks_ms(), press_start)
        if held_ms >= LONG_MIN_MS:
            trigger_action("long")
            # Wait until released so holding never fires twice
            while button.value() == 0:
                attract_step()
                time.sleep_ms(30)
            return
        if held_ms >= CHARGE_SHOW_MS:
            render_hold_bar(held_ms)
        time.sleep_ms(8)
    trigger_action("short")


def main():
    print("\n=== 3cDinDong Pushbutton (ESP32-C3) ===")
    print("short -> http://" + HOST + SHORT_ENDPOINT)
    print("long  -> http://" + HOST + LONG_ENDPOINT)
    print("RGB strip: GPIO", RGB_PIN, "(D10), LEDs:", NUM_LEDS)
    attract_step()

    print("Ready! Waiting for button press on GPIO", BUTTON_PIN)
    last_keepalive = time.ticks_ms()

    while True:
        if button.value() == 0:
            time.sleep_ms(DEBOUNCE_MS)
            if button.value() == 0:
                handle_button_press()
                last_keepalive = time.ticks_ms()
                time.sleep_ms(COOLDOWN_MS)

        if not countdown_step():
            attract_step()
        poll_keepalive_reply()

        now = time.ticks_ms()
        wifi_tick()

        # Tiny 2-way DNS keep-alive every 45s (minimal airtime, detects silent AP drops)
        if time.ticks_diff(now, last_keepalive) >= WIFI_KEEPALIVE_MS:
            last_keepalive = now
            send_keepalive_probe()

        time.sleep_ms(18)
