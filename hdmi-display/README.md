# HDMI Display (Raspberry Pi `/dev/fb0`)

Drives the vertical `400×1280` HDMI bar display (`LC0784-01`) attached to the `c3dingdong` Raspberry Pi directly over the Linux framebuffer (`/dev/fb0`), in plain Python 3 with zero external dependencies.

- Shows a 40C3 ("Model Citizens") animation with blinking **`TAKE OFF PHONE FOR ANIMATION`**.
- When the telephone receiver is lifted (active SIP/RTP call), switches to **`PLEASE DIAL 1-2-3-4-5-6-7-8-9 OR 0 FOR ANIMATIONS`** with an animated DTMF keypad.
- Automatically switches to a beat-synced **`YOU GOT RICKROLLED`** screen (with dancing pixel-art Rick Astley) whenever `rickroll` is triggered via pushbutton or phone call.

## Deploy & Auto-Update

Push changes in `hdmi-display/` to `main`. The Pi runs `hdmi-display/run_and_watch.sh`, which checks GitHub every **15 seconds**, resets `~/fun-with-leds` to `origin/main`, syntax-checks `40c3_display.py`, and restarts the HDMI display automatically (without touching the `intercom` service or needing root/reboot).

## One-time Setup on the Pi

The user only needs membership in `video` (and optionally `tty` to hide the console cursor):

```sh
git clone https://github.com/ammoniak/fun-with-leds.git ~/fun-with-leds
nohup ~/fun-with-leds/hdmi-display/run_and_watch.sh >/tmp/hdmi-display.log 2>&1 </dev/null &
```

## Preview Locally (without `/dev/fb0`)

```sh
python3 hdmi-display/40c3_display.py --test-ppm preview.ppm --test-size 400x1280
```
