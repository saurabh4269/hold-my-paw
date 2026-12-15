#!/bin/bash
# Every shot of the film, captured headlessly from ui/v2 + runs/suite-enforce (and suite-open for one shot).
set -e
cd "$(dirname "$0")/.."
O=remotion/public/hmp/shots; C=tools/cap.sh
r() { FPS=30 $C replay "$@"; }          # replay PAGE START SPEED SECS OUT [QUERY] [SIZE]
h() { FPS=15 $C hold "$@"; }            # hold PAGE AT SECS OUT [QUERY] [SIZE]
r film.html 7.2 0.75 4.4 $O/coA
r film.html 46.55 0.5 1.0 $O/coB
h film.html 47.0 6 $O/coB2
h toy.html 2.5 21 $O/toyN "theme=night" 960x1080
h film.html 12.6 4.5 $O/ins1
r film.html 12.9 1 3.9 $O/ins2
h film.html 16.5 6 $O/h165
h film.html 17.3 4 $O/h173
h film.html 20.5 8.5 $O/tw
h film.html 21.6 6 $O/b1a
r film.html 22.2 1 1.2 $O/b1b
h film.html 22.6 5 $O/b1c
r film.html 71.2 0.25 18.5 $O/atk
r phone.html 73.0 0.2 9.5 $O/phoneA
RUN=suite-open r phone.html 71.2 0.75 4.6 $O/open
h phone.html 80 6 $O/fin
h film.html 18.4 11 $O/night "theme=night"
h phone.html 80 14 $O/phoneN "theme=night"
echo ALL DONE
