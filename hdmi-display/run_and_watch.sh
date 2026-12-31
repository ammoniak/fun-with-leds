#!/usr/bin/env bash
# Runs the Raspberry Pi HDMI framebuffer display from this git repo and checks
# GitHub every 15 seconds for updates to hdmi-display/.
# Runs completely in user-space (only needs video/tty group membership; no sudo).

set -u

REPO="${REPO:-$HOME/fun-with-leds}"
BRANCH="${BRANCH:-main}"
SCRIPT="$REPO/hdmi-display/40c3_display.py"
WATCHER="$REPO/hdmi-display/run_and_watch.sh"
WATCHER_SUM="$(cksum <"$WATCHER")"  # of the version that is running
TOKEN_FILE="${TOKEN_FILE:-$HOME/.dingdong_token}"
FPS="${FPS:-15}"
POLL_INTERVAL="${POLL_INTERVAL:-15}"

CHILD_PID=""

start_display() {
    if ! python3 -m py_compile "$SCRIPT" 2>/dev/null; then
        echo "[hdmi-watch] syntax error in $SCRIPT, refusing to start"
        return 1
    fi
    # Close flock's file (descriptor 3, see install_autostart.sh): if the display kept it open, it would
    # hold the lock after this watcher died, and the watchdog could not start a new one.
    nice -n 15 python3 -u "$SCRIPT" --fps "$FPS" --api-token-file "$TOKEN_FILE" 3>&- &
    CHILD_PID=$!
    echo "[hdmi-watch] started 40c3_display.py (pid=$CHILD_PID)"
}

stop_display() {
    if [ -n "$CHILD_PID" ] && kill -0 "$CHILD_PID" 2>/dev/null; then
        kill "$CHILD_PID" 2>/dev/null || true
        wait "$CHILD_PID" 2>/dev/null || true
    fi
    CHILD_PID=""
}

trap 'echo "[hdmi-watch] stopping..."; stop_display; exit 0' INT TERM

# A display left over from a watcher that was killed would draw over ours.
pkill -u "$(id -u)" -f "^python3 -u $SCRIPT" && sleep 1

start_display

while true; do
    sleep "$POLL_INTERVAL"

    # Restart child if it crashed
    if [ -z "$CHILD_PID" ] || ! kill -0 "$CHILD_PID" 2>/dev/null; then
        echo "[hdmi-watch] display process exited, restarting..."
        start_display
    fi

    # Check GitHub for new commits on origin/main
    if git -C "$REPO" fetch --quiet origin "$BRANCH" 2>/dev/null; then
        OLD=$(git -C "$REPO" rev-parse HEAD)
        NEW=$(git -C "$REPO" rev-parse "origin/$BRANCH")
        if [ "$OLD" != "$NEW" ]; then
            CHANGED=$(git -C "$REPO" diff --name-only "$OLD" "$NEW" -- hdmi-display/ || true)
            git -C "$REPO" reset --quiet --hard "origin/$BRANCH"
            echo "[hdmi-watch] updated repo $OLD -> $NEW"
            if [ -n "$CHANGED" ]; then
                echo "[hdmi-watch] hdmi-display/ changed:"
                echo "$CHANGED"
                if python3 -m py_compile "$SCRIPT" 2>/dev/null; then
                    stop_display
                    start_display
                else
                    echo "[hdmi-watch] syntax error in updated $SCRIPT — keeping old process running!"
                fi
            fi
            # Continue as the new version of this script, if it changed and both scripts parse.
            if [ "$(cksum <"$WATCHER")" != "$WATCHER_SUM" ] && bash -n "$WATCHER" \
                    && python3 -m py_compile "$SCRIPT" 2>/dev/null; then
                echo "[hdmi-watch] run_and_watch.sh changed, restarting it"
                stop_display
                exec /bin/bash "$WATCHER"
            fi
        fi
    fi
done
