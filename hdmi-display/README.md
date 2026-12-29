# HDMI Display (Raspberry Pi `/dev/fb0`)

Drives the vertical `400×1280` HDMI bar display (`LC0784-01`) attached to the `c3dingdong` Raspberry Pi directly over the Linux framebuffer (`/dev/fb0`), in plain Python 3 with zero external dependencies.

- **Idle screen:** 40C3 ("Model Citizens") style showing **`CONNECTED TO DECT / (LUXERIA ANALOG TELEPHONE)`** with `* TEL: 5891 - 40C3 *` in the footer.
- **Incoming call / live talk:** Polls the local intercom status API (`http://127.0.0.1:8080/`) every 0.25 s and switches immediately to a bright high-visibility **`(( ON AIR ))` — `TALK LOUD AND CLEARLY! / MUMBLING ISNT AN OPTION!`** screen.

## Deploy & Auto-Update

Push changes in `hdmi-display/` to `main`. The Pi runs `hdmi-display/run_and_watch.sh`, which checks GitHub every **15 seconds**, resets `~/fun-with-leds` to `origin/main`, syntax-checks `40c3_display.py`, and restarts the HDMI display automatically (without touching the `intercom` service or needing root/reboot).

## One-time Setup on the Pi

The user only needs membership in `video` (and optionally `tty` to hide the console cursor):

```sh
git clone https://github.com/ammoniak/fun-with-leds.git ~/fun-with-leds
# Optional: store the intercom guest token locally (not in git) for ON-AIR call detection
printf '%s\n' '<GUEST_TOKEN>' > ~/.dingdong_token && chmod 600 ~/.dingdong_token
nohup ~/fun-with-leds/hdmi-display/run_and_watch.sh >/tmp/hdmi-display.log 2>&1 </dev/null &
```

## Preview Locally (without `/dev/fb0`)

```sh
python3 hdmi-display/40c3_display.py --test-ppm idle.ppm --test-size 400x1280
python3 hdmi-display/40c3_display.py --test-ppm call.ppm --test-size 400x1280 --test-call
```
