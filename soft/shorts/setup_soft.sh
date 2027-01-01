#!/bin/bash
# Puts the soft arms scene next to a copy of the kit, on local disk.   bash setup_soft.sh [workdir] [kitdir]
set -e; H=$(cd "$(dirname "$0")"; pwd); W=${1:-$HOME/sf}; K=${2:-$(cd "$H/../.."; pwd)/round21_kit}
mkdir -p "$W"; cp -r "$K"/. "$W"/; cp "$H"/*.py "$W"/; cp -r "$H/../sound" "$W"/; mkdir -p "$W/data"; cp "$H"/../data/*.npz "$W/data/"; cd "$W"
bash setup.sh; . ./env.sh
sed -i "s/s.render(1,\[f'/s.render(int(os.environ.get('WORKERS','1')),[f'/" r21/film.py   # WORKERS=2: two pictures at a time
[ -f tex/clouds_soft.png ] || $PY -c "import cv2; cv2.imwrite('tex/clouds_soft.png',cv2.GaussianBlur(cv2.imread('tex/clouds_golden.png',-1),(0,0),5.5))"
echo "ready: cd $W && . ./env.sh && \$PY soft.py still 2.06,15.4   (face.py make, soft.py make, the five films: versions.py)"
