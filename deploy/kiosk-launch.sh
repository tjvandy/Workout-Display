#!/bin/sh
# Waits for the backend to actually accept connections before launching the
# kiosk browser (systemd unit ordering only guarantees process start, not
# that uvicorn is serving yet) — otherwise Chromium shows a permanent
# connection-error page with no user around to hit reload.

URL="http://localhost:8000/"

until curl --silent --fail "$URL" > /dev/null 2>&1; do
  sleep 1
done

exec chromium \
  --kiosk \
  --noerrdialogs \
  --disable-infobars \
  --no-first-run \
  --ozone-platform=wayland \
  --start-maximized \
  --password-store=basic \
  --autoplay-policy=no-user-gesture-required \
  "$URL"
