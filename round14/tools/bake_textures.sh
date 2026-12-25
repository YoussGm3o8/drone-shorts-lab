#!/bin/bash
# Makes the textures the renderer needs (not in git, about 800 MB). Needs scikit-image, scipy and Pillow, and WII_CHROME set.
set -e; cd "$(dirname "$0")/.."; mkdir -p engine/tex; python tools/mktex.py; python tools/mkland.py
node engine/bake.mjs sky:day sky:gold sky:dusk plants:day; python tools/gold_plants.py; python tools/dusk_plants.py
