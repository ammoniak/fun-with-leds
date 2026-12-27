#!/bin/sh
# Pull new commits from GitHub; on changes, refresh the systemd units and restart the displays.
# Runs as root from fun-with-leds-update.timer.
set -eu

REPO=/home/debian/fun-with-leds
BRANCH=main
UNITS="luxeria-display.service fun-with-leds-update.service fun-with-leds-update.timer"

git_() { runuser -u debian -- git -C "$REPO" "$@"; }

git_ fetch --quiet origin "$BRANCH"
old=$(git_ rev-parse HEAD)
new=$(git_ rev-parse "origin/$BRANCH")
[ "$old" = "$new" ] && exit 0

# The VM's checkout is never edited by hand, so just match GitHub exactly.
git_ reset --quiet --hard "origin/$BRANCH"
echo "updated $old -> $new"

reload=no
for unit in $UNITS; do
    if ! cmp -s "$REPO/deploy/$unit" "/etc/systemd/system/$unit"; then
        install -m 644 "$REPO/deploy/$unit" "/etc/systemd/system/$unit"
        echo "installed $unit"
        reload=yes
    fi
done
[ "$reload" = yes ] && systemctl daemon-reload

systemctl restart luxeria-display.service
