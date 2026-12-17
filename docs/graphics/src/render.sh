#!/bin/sh
# Render the README graphics to PNG with headless Chrome. Run from this folder:  sh render.sh
# Each graphic is 1600 CSS px wide; the height is measured from the page.
set -e
CHROME="${CHROME:-google-chrome}"
OUT=../
for name in banner findings layers flightpath gate; do
  case $name in
    banner) H=760;; findings) H=1040;; layers) H=900;; flightpath) H=900;; gate) H=1000;;
  esac
  "$CHROME" --headless=new --no-sandbox --disable-gpu --hide-scrollbars --allow-file-access-from-files \
    --force-device-scale-factor=1 --window-size=1600,$H --screenshot="$OUT/$name.png" "file://$(pwd)/$name.html" >/dev/null 2>&1
  echo "rendered $name.png"
done
