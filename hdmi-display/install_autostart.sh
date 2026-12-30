#!/usr/bin/env bash
# Installs reboot-safe user crontab autostart + 1-minute flock watchdog for the
# Raspberry Pi HDMI display (no root/sudo needed; requires video/tty group).

set -euo pipefail

REPO="${REPO:-$HOME/fun-with-leds}"
WATCHER="$REPO/hdmi-display/run_and_watch.sh"
LOCK="/tmp/hdmi-display.lock"
LOG="/tmp/hdmi-display.log"
CMD="/usr/bin/flock -n $LOCK /bin/bash $WATCHER >>$LOG 2>&1"

EXISTING="$(crontab -l 2>/dev/null | grep -v 'hdmi-display/run_and_watch.sh' || true)"
{
    if [ -n "$EXISTING" ]; then
        printf '%s\n' "$EXISTING"
    fi
    printf '@reboot %s\n' "$CMD"
    printf '* * * * * %s\n' "$CMD"
} | crontab -

nohup /usr/bin/flock -n "$LOCK" /bin/bash "$WATCHER" >>"$LOG" 2>&1 </dev/null &
echo "Installed crontab autostart (@reboot + 1m flock watchdog) and ensured display is running."
