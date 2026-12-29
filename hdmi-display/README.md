# HDMI Display (Raspberry Pi `/dev/fb0`)

Drives the vertical `400×1280` HDMI bar display (`LC0784-01`) attached to the `c3dingdong` Raspberry Pi directly over the Linux framebuffer (`/dev/fb0`), in plain Python 3 with zero external dependencies.

- Shows a 40C3 ("Model Citizens") animation with blinking **`TAKE OFF PHONE FOR ANIMATION`**.
- When the telephone receiver is lifted (`GET http://127.0.0.1:8080/display`), switches to **`PLEASE DIAL 1-2-3-4-5-6-7-8-9 OR 0`** + **`ONLY 1 NUMBER!`** + **`FOR ANIMATIONS`** with an animated DTMF keypad.
- When a number is dialed (or a clip is triggered via pushbutton), displays **`YOU SUCCESSFULLY DIALED <N>`** together with custom pixel-art animations matching every clip (`YOU GOT RICKROLLED`, Pippi Langstrumpf, Explosion, Pink Fluffy Unicorns, Unattended Luggage, WLAN Kabel, Döner mit allem, Windows XP Error, Tetris, Simpsons, Elevator, Jeannie, Happy Cat, Umparken, Bahn/SBB, Fahrplan, Live On-Air, and any random clip).
- Ends every idle minute with the 20 second intro **Döner Orbit** (`luxeria/orbit.py`); also plays with clips named "orbit". Interval: `ORBIT_EVERY`. Preview: `--test-clip orbit --test-time 6`. The Pi only restarts for changes in `hdmi-display/`, so touch a file there when only `luxeria/orbit.py` changed.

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
