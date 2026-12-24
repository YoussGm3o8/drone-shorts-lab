#!/bin/bash
# Makes the textures the renderer needs (not in git, about 420 MB). Needs scikit-image, scipy and Pillow, and WII_CHROME set.
set -e; cd "$(dirname "$0")/.."; mkdir -p engine/tex; python tools/mktex.py; python tools/mkland.py
node engine/bake.mjs sky:day sky:night plants:day; python tools/night_plants.py
