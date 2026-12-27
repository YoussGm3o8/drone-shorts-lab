#!/bin/bash
# ./rn.sh short [workers]: all frames, thumbnail, sound, out/<short>.mp4. Says RENDERED when it's really done. Picks up where it stopped if Chrome hangs on a frame
cd "$(dirname "$0")"; . ./env.sh; n=$1; mkdir -p out/$n
for t in 1 2 3 4; do node engine/render.mjs shorts/$n.js out/$n --workers ${2:-3} --meta out/$n.json ${3:-} && ok=1 && break; echo "try $t stopped, going on"; done
[ "$ok" ] && node engine/render.mjs shorts/$n.js out/${n}_s --still thumb --force && $PY tools/finish.py $n out/$n out/$n.json out/$n.mp4 && echo RENDERED $n
