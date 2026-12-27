# fun-with-leds

Animations for the Luxeria LED displays, streamed as raw RGB frames over UDP.

| Display | Address | Size | Frame |
|---|---|---|---|
| round | `151.218.14.87:54321` | 9 rows × 110 pixels (wraps around) | 2970 bytes |
| square | `151.218.14.75:54321` | 24 rows × 48 pixels | 3456 bytes |

Each frame is one UDP packet: rows top to bottom, pixels left to right, 3 bytes per pixel (R, G, B).

`luxeria_display.py` scrolls "Luxeria" (one white and one black copy) over seven backgrounds
that switch every 30 seconds with a 3 second crossfade: a Perlin-noise rainbow, an aurora,
matrix-style digital rain, a Swiss station sign saying "Transalpin" (without the Luxeria text), a building with blinking windows (after the CCC's Blinkenlights), a
unicorn puking a rainbow and the launch of the CCC rocket Fairydust. Both displays are driven from one loop at 24 fps, and the schedule
follows the wall clock, so they switch backgrounds at the same moment. Plain Python 3, no
dependencies. Settings (displays, text, colors, speeds, interval) are at the top of the script.

## Run

```sh
python3 luxeria_display.py
```

## QR code

After all backgrounds, the square display shows a QR code with a headline for 15 seconds, while
the round one keeps animating. Then the backgrounds start over on both.
Only a 21×21 code fits, so use a short link. This writes `qr_code.txt` (needs `qrencode`):

```sh
./make_qr.sh https://is.gd/abc123
```

Commit `qr_code.txt` to deploy it; if that file is missing or damaged, the QR phase is off. The script checks
every minute that the link (including the page it redirects to) is reachable. If it isn't when the QR phase
starts, the square display keeps animating instead. Headline, duration, brightness and
inverted colors are the `QR_*` settings in `luxeria_display.py`.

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
