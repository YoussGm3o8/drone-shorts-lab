#!/bin/bash
# ./mt.sh short: timing only, then the sound levels
cd "$(dirname "$0")"; . ./env.sh; node engine/render.mjs shorts/$1.js out/mt_$1 --range 0:1 --force --workers 1 --meta out/$1.json >/dev/null && $PY tools/comp.py $1
