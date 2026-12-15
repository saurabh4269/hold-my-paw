#!/bin/bash
# usage: ui/v2/shoot.sh PAGE AT OUT.png [WxH]   (needs ui/v2/serve.py running on :5584, or set PORT)
# Headless Chrome screenshot of one frozen moment of the feed. PAGE is film.html, toy.html or parent.html.
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
SIZE="${4:-1920,1080}"
"$CHROME" --headless=new --hide-scrollbars --force-device-scale-factor=1 --window-size="$SIZE" \
  --virtual-time-budget=5000 --screenshot="$3" "http://127.0.0.1:${PORT:-5584}/$1?at=$2" 2>/dev/null
echo "$3"
