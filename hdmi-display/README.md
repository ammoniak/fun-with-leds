# HDMI Display (Raspberry Pi `/dev/fb0`)

Drives the vertical `400×1280` HDMI bar display (`LC0784-01`) attached to the `c3dingdong` Raspberry Pi directly over the Linux framebuffer (`/dev/fb0`), in plain Python 3 with zero external dependencies.

- Shows a 40C3 ("Model Citizens") animation with blinking **`TAKE OFF PHONE FOR ANIMATION`**.
- When the telephone receiver is lifted (`GET http://127.0.0.1:8080/display`), switches to **`PLEASE DIAL 1-2-3-4-5-6-7-8-9 OR 0`** + **`ONLY 1 NUMBER!`** + **`FOR ANIMATIONS`** with an animated DTMF keypad.
- When a number is dialed (or a clip is triggered via pushbutton), displays **`YOU SUCCESSFULLY DIALED <N>`** together with custom pixel-art animations matching every clip (`YOU GOT RICKROLLED`, Pippi Langstrumpf, Explosion, Pink Fluffy Unicorns, Unattended Luggage, WLAN Kabel, Döner mit allem, Windows XP Error, Tetris, Simpsons, Elevator, Jeannie, Happy Cat, Umparken, Bahn/SBB, Fahrplan, Live On-Air, and any random clip).

## Deploy & Auto-Update

Push changes in `hdmi-display/` to `main`. The Pi runs `hdmi-display/run_and_watch.sh`, which checks GitHub every **15 seconds**, resets `~/fun-with-leds` to `origin/main`, syntax-checks `40c3_display.py`, and restarts the HDMI display automatically (without touching the `intercom` service or needing root/reboot).

## One-time Setup & Reboot Autostart on the Pi

The user only needs membership in `video` (and optionally `tty` to hide the console cursor). Running `install_autostart.sh` starts the watcher immediately and registers an `@reboot` + 1-minute `flock` watchdog in the user's `crontab` so the display recovers automatically after any reboot or power cut:

```sh
git clone https://github.com/ammoniak/fun-with-leds.git ~/fun-with-leds
~/fun-with-leds/hdmi-display/install_autostart.sh
```

## Preview Locally (without `/dev/fb0`)

```sh
python3 hdmi-display/40c3_display.py --test-ppm preview.ppm --test-size 400x1280
```
