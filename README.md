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
| `emulator.py`, `emulator.html` | both displays in the browser, for local development |
| `backgrounds/` | one file per background, shown in the order of their file names; see `backgrounds/README.md` for adding one |
| `luxeria/font.py` | pixel font |
| `luxeria/gfx.py` | helpers for the backgrounds (Perlin noise, color mixing) |
| `luxeria/speaker.py` | sound waves while the loudspeaker plays, and their settings |
| `luxeria/loader.py` | reads the backgrounds |
| `hdmi-display/` | 40C3 HDMI framebuffer display on the `c3dingdong` Raspberry Pi (auto-updates from `main`) |

## Run

```sh
python3 luxeria_display.py
```

## Emulator

`emulator.py` stands in for both displays while you work on an animation. It receives the same UDP
packets and draws them in the browser (plain Python 3, no dependencies):

```sh
python emulator.py                                             # opens http://127.0.0.1:8054
python luxeria_display.py --host 127.0.0.1                     # in a second terminal: the whole show
python luxeria_display.py --host 127.0.0.1 --background unicorn  # only this background
python luxeria_display.py --host 127.0.0.1 --sound Explosion   # what shows while that clip plays
```

With `--host` nothing is sent to the real displays. Restart `luxeria_display.py` after changing an
animation; the emulator can keep running. Drag the round display to turn it.

Any other program can send to it as well: it listens on UDP port 54321 and tells the displays apart by
the packet size (see the table above). `--listen 0.0.0.0` also accepts frames from other machines.

## Preview as GIF

See an animation as a GIF, without any display (needs `pip install pillow`):

```sh
python preview.py                    # list the backgrounds
python preview.py unicorn            # -> preview_unicorn.gif
python preview.py --sound Explosion  # what shows while that clip plays
```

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

While the loudspeaker plays something, both displays show sound waves coming out of a
loudspeaker, or out of a talking face if it is a voice (red waves: someone is speaking live). Clips with a name
like "explosion", "bomb" or "boom" (`EXPLOSION_CLIPS`) set off a mushroom cloud instead, "unicorn" shows dancing unicorns, "gepaeck" a
lonely suitcase, "wlan" a Wi-Fi cable, "fahrplan" a
departure board and a train, and "rickroll" its background.
The script asks the speaker twice a second, with the guest token that `SPEAKER_LINK` leads to. To set that, copy
`speaker_secrets.example.py` to `speaker_secrets.py` and fill in the link, also on the VM; the file is not in git.
Without it, or if the speaker cannot be reached, nothing changes on the displays.

## Push button

`button/` is the MicroPython program of the push button (ESP32-C3 with 65 LEDs around it). A short press or a
long one (2 s) calls `/button?press=short` or `long` on the loudspeaker, which decides what to play. To
install it, copy `button_secrets.example.py` to `button_secrets.py`, fill in the token, and run
`button/deploy.sh COM3` (needs `pip install mpremote "mpy-cross==1.29.*"`). The token file is not in git.

## HDMI display

`hdmi-display/` drives the vertical `400×1280` HDMI bar display on the `c3dingdong` Raspberry Pi directly
over `/dev/fb0` (plain Python 3, no dependencies). Push changes in `hdmi-display/` to `main` and the Pi
auto-updates every 15 seconds via `hdmi-display/run_and_watch.sh`. See `hdmi-display/README.md` for setup
and local preview commands. The intercom guest token lives locally in `~/.dingdong_token` (not in git).
