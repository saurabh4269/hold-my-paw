#!/bin/bash
# Headless capture helpers for the Hold My Paw film (virtual clock; serve.py feed rewritten per frame).
#   hold  PAGE AT SECS OUT [QUERY] [SIZE]   frozen feed at AT, page alive (CSS keeps moving)
#   replay PAGE START SPEED SECS OUT [QUERY] [SIZE]   feed advances START + t*SPEED
set -e
REPO=$(cd "$(dirname "$0")/../../.." && pwd)   # the repo root
CAP=${CAP:?set CAP to the shared frame-capture script (capture.mjs; not part of this repo)}
FEED='/(state|toystate|attacks|results)$'
SETTLE=${SETTLE:-1.5}
mode=$1; shift
case $mode in
  hold)   page=$1 at=$2 secs=$3 out=$4 q=${5:-} size=${6:-1920x1080}
          node $CAP --server "python3 ui/v2/serve.py runs/${RUN:-suite-enforce} --port {port}" --cwd $REPO --page $page \
            --query "$q" --feed-at "$FEED" --at-start $at --at-speed 0 --fps ${FPS:-30} --start $SETTLE --duration $secs \
            --size $size --format jpeg --quality 90 --quiet --out $out ;;
  replay) page=$1 st=$2 sp=$3 secs=$4 out=$5 q=${6:-} size=${7:-1920x1080}
          # frame 0 shows run time st: at = (st - SETTLE*sp) + vt*sp
          a0=$(python3 -c "print($st - $SETTLE*$sp)")
          node $CAP --server "python3 ui/v2/serve.py runs/${RUN:-suite-enforce} --port {port}" --cwd $REPO --page $page \
            --query "$q" --feed-at "$FEED" --at-start $a0 --at-speed $sp --fps ${FPS:-30} --start $SETTLE --duration $secs \
            --size $size --format jpeg --quality 90 --quiet --out $out ;;
esac
echo "ok $out"
