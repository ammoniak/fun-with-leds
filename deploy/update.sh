#!/bin/sh
# Pull new commits from GitHub; on changes, refresh the systemd units and restart the displays.
# Runs as root from fun-with-leds-update.timer, from an installed copy (/usr/local/sbin/fun-with-leds-update)
# so a commit that breaks or removes this file can't stop future updates.
set -eu

REPO=/home/debian/fun-with-leds
BRANCH=main
DEPLOYED=/var/lib/fun-with-leds-deployed  # the last commit that was installed completely
UNITS="luxeria-display.service fun-with-leds-update.service fun-with-leds-update.timer"

git_() { runuser -u debian -- git -C "$REPO" "$@"; }

git_ fetch --quiet origin "$BRANCH"
old=$(cat "$DEPLOYED" 2>/dev/null || true)
new=$(git_ rev-parse "origin/$BRANCH")
[ "$old" = "$new" ] && exit 0

# The VM's checkout is never edited by hand, so just match GitHub exactly.
git_ reset --quiet --hard "origin/$BRANCH"
echo "updating ${old:-(unknown)} -> $new"

# If anything below fails, the script stops and the next run does all of it again.
for unit in $UNITS; do
    if ! cmp -s "$REPO/deploy/$unit" "/etc/systemd/system/$unit"; then
        install -m 644 "$REPO/deploy/$unit" "/etc/systemd/system/$unit"
        echo "installed $unit"
    fi
done
systemctl daemon-reload
# A changed timer only picks up its new schedule once restarted.
systemctl restart fun-with-leds-update.timer

# Refresh the installed copy of this script for the next run (only if the new one parses).
if [ -f "$REPO/deploy/update.sh" ] && sh -n "$REPO/deploy/update.sh" \
        && ! cmp -s "$REPO/deploy/update.sh" /usr/local/sbin/fun-with-leds-update; then
    install -m 755 "$REPO/deploy/update.sh" /usr/local/sbin/fun-with-leds-update
    echo "installed update.sh"
fi

systemctl restart luxeria-display.service
echo "$new" > "$DEPLOYED"
