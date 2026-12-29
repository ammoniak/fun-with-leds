# fun-with-leds

Animations for the Luxeria LED displays, streamed as raw RGB frames over UDP.

| Display | Address | Size | Frame |
|---|---|---|---|
| round | `151.218.14.87:54321` | 9 rows × 110 pixels (wraps around) | 2970 bytes |
| square | `151.218.14.75:54321` | 24 rows × 48 pixels | 3456 bytes |

Each frame is one UDP packet: rows top to bottom, pixels left to right, 3 bytes per pixel (R, G, B).

`luxeria_display.py` scrolls "Luxeria" (one white and one black copy) over eight backgrounds
that switch every 30 seconds with a 3 second crossfade: a Perlin-noise rainbow, an aurora,
matrix-style digital rain, a Swiss station sign saying "Transalpin" (without the Luxeria text), a building with blinking windows (after the CCC's Blinkenlights), a
unicorn puking a rainbow, the launch of the CCC rocket Fairydust and a one-line cartoon about a rocket that will not start (without the Luxeria text). Both displays are driven from one loop at 24 fps, and the schedule
follows the wall clock, so they switch backgrounds at the same moment. Plain Python 3, no
dependencies. Settings (displays, text, speeds, interval) are at the top of the script.

## Layout

| Path | Contents |
|---|---|
| `luxeria_display.py` | settings, text, schedule and the loop that sends the frames; this is what you start |
| `backgrounds/` | one file per background, shown in the order of their file names; see `backgrounds/README.md` for adding one |
| `luxeria/font.py` | pixel font |
| `luxeria/gfx.py` | helpers for the backgrounds (Perlin noise, color mixing) |
| `luxeria/qr.py` | QR code phase and its settings |
| `luxeria/speaker.py` | sound waves while the loudspeaker plays, and their settings |
| `luxeria/loader.py` | reads the backgrounds |

## Run

```sh
python3 luxeria_display.py
```

## QR code

Every two or three backgrounds (`QR_AFTER`), the square display shows a QR code with a headline for
15 seconds, while the round one already starts the next background.
Only a 21×21 code fits, so use a short link. This writes `qr_code.txt` (needs `qrencode`):

```sh
./make_qr.sh https://is.gd/abc123
```

Commit `qr_code.txt` to deploy it; if that file is missing or damaged, the QR phase is off. The script checks
every minute that the link (including the page it redirects to) is reachable. If it isn't when the QR phase
starts, the square display keeps animating instead. Headline, duration, brightness and
inverted colors are the `QR_*` settings in `luxeria/qr.py`.

## Deploy (leds.canihaz.cloud)

Push to `main`. The VM checks GitHub every 15 seconds (`fun-with-leds-update.timer`), and on new
commits `deploy/update.sh` resets its checkout in `/home/debian/fun-with-leds` to `origin/main`,
installs any changed unit files from `deploy/` and restarts `luxeria-display`.

```sh
journalctl -u luxeria-display -f          # display log
journalctl -u fun-with-leds-update -f     # update log
sudo systemctl start fun-with-leds-update # update now instead of waiting
```

One-time setup on a fresh VM:

```sh
sudo apt-get install -y git python3
git clone https://github.com/ammoniak/fun-with-leds.git ~/fun-with-leds
sudo install -m 644 ~/fun-with-leds/deploy/*.service ~/fun-with-leds/deploy/*.timer /etc/systemd/system/
sudo install -m 755 ~/fun-with-leds/deploy/update.sh /usr/local/sbin/fun-with-leds-update
sudo systemctl daemon-reload
sudo systemctl enable --now luxeria-display fun-with-leds-update.timer
```

## Loudspeaker

While the loudspeaker behind the QR code plays something, both displays show sound waves coming out of a
loudspeaker, or out of a talking face if it is a voice (red waves: someone is speaking live). Clips with a name
like "explosion", "bomb" or "boom" (`EXPLOSION_CLIPS`) set off a mushroom cloud instead, "fahrplan" shows a
departure board and a train, and "rickroll" its background. The QR code
stays on while it is shown. The script asks the speaker once a second, with the guest token from the link in
`qr_code.txt`. If the speaker cannot be reached, nothing changes on the displays. Turn it off with
`SPEAKER_ENABLED = False` in `luxeria/speaker.py`.

## Push button

`button/` is the MicroPython program of the push button (ESP32-C3 with 65 LEDs around it). A short press or a
long one (2 s) calls `/button?press=short` or `long` on the loudspeaker, which decides what to play. To
install it, copy `button_secrets.example.py` to `button_secrets.py`, fill in the token, and run
`button/deploy.sh COM3` (needs `pip install mpremote "mpy-cross==1.29.*"`). The token file is not in git.
