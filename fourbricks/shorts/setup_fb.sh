#!/bin/bash
# Puts the four podium scene next to a copy of the kit, on local disk.   bash setup_fb.sh [workdir] [kitdir]
set -e; H=$(cd "$(dirname "$0")"; pwd); W=${1:-$HOME/fb}; K=${2:-$(cd "$H/../.."; pwd)/round21_kit}
mkdir -p "$W"; cp -r "$K"/. "$W"/; cp "$H"/*.py "$W"/; cp -r "$H/../sound" "$W"/; mkdir -p "$W/data"; cp "$H"/../data/*.npz "$W/data/"; cd "$W"
bash setup.sh; . ./env.sh
echo "ready: cd $W && . ./env.sh && \$PY fb.py still 0.5,28.3   (all shots: fb.py make, the five films: versions.py)"
