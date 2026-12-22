#!/bin/bash
# ./render.sh limbo [workers] : draw every frame of one short, mix the sound, encode out/limbo.mp4 (about 25 min on 4 CPU cores)
set -e; cd "$(dirname "$0")"; n=$1; mkdir -p out/$n
node engine/render.mjs shorts/$n.js out/$n --workers ${2:-3} --meta out/$n.json --force
node engine/render.mjs shorts/$n.js out/${n}_s --still thumb --force
python tools/finish.py $n out/$n out/$n.json out/$n.mp4
