#!/bin/sh
# Waits for the backend to actually accept connections before launching the
# kiosk browser (systemd unit ordering only guarantees process start, not
# that uvicorn is serving yet) — otherwise Chromium shows a permanent
# connection-error page with no user around to hit reload.
#
# Raspberry Pi OS has shipped the Chromium browser under two different
# command names across releases/images (`chromium-browser` and plain
# `chromium`) — detect whichever is actually installed instead of assuming,
# since guessing wrong means this script silently does nothing when run
# from autostart (no terminal around to show the "command not found").
#
# Logs to ~/.workout-display/kiosk-launch.log so a silent failure (either
# one) can actually be diagnosed after the fact.

URL="http://localhost:8000/"
LOG="$HOME/.workout-display/kiosk-launch.log"
mkdir -p "$(dirname "$LOG")"

log() {
  echo "$(date '+%Y-%m-%d %H:%M:%S') $1" >> "$LOG"
}

log "kiosk-launch.sh starting, waiting for backend at $URL"
until curl --silent --fail "$URL" > /dev/null 2>&1; do
  sleep 1
done
log "backend is up"

if command -v chromium-browser > /dev/null 2>&1; then
  BROWSER=chromium-browser
elif command -v chromium > /dev/null 2>&1; then
  BROWSER=chromium
else
  log "ERROR: neither chromium-browser nor chromium found in PATH"
  exit 1
fi
log "launching $BROWSER"

exec "$BROWSER" \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --no-first-run \
  --ozone-platform=wayland \
  --start-maximized \
  --password-store=basic \
  --autoplay-policy=no-user-gesture-required \
  "$URL"
