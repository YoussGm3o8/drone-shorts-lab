#!/bin/bash
# Sets up everything the kit needs on a fresh machine: system packages, a python with Blender in it, textures.  bash setup.sh
# Python 3.13 is needed, Blender's python package exists for that one only.
set -e; cd "$(dirname "$0")"; K=$PWD; V=${R21_VENV:-$K/venv}; S=; [ "$(id -u)" = 0 ] || S=sudo
$S apt-get install -y -qq ffmpeg fluidsynth musescore-general-soundfont fonts-inter fonts-dejavu-core python3.13-venv libxkbcommon0 libxxf86vm1 libxfixes3 libxi6 libsm6 libgl1 libegl1 >/tmp/r21_apt.log 2>&1 || { $S apt-get update -qq; $S apt-get install -y -qq ffmpeg fluidsynth musescore-general-soundfont fonts-inter fonts-dejavu-core libxkbcommon0 libxxf86vm1 libxfixes3 libxi6 libsm6 libgl1 libegl1 >/tmp/r21_apt.log 2>&1; } || echo "apt had trouble, see /tmp/r21_apt.log"
[ -x $V/bin/python ] || python3.13 -m venv $V
$V/bin/python -m pip install -q --disable-pip-version-check bpy==5.3.1 numpy opencv-python-headless scipy pillow soundfile OpenEXR
mkdir -p tex out; [ -f tex/brick_c.png ] || { $V/bin/python r21/tex.py asphalt concrete dirt rock & $V/bin/python r21/tex.py sand snow cardboard plaster & $V/bin/python r21/tex.py wood scratch macro smoke brick & wait; }
for k in fair golden high storm; do [ -f tex/clouds_$k.png ] || $V/bin/python -m r21.clouds $k & done; wait
echo "export PY=$V/bin/python R21_CACHE=\${R21_CACHE:-/tmp/r21cache}; unset DISPLAY" > env.sh
$V/bin/python -c "import bpy; print('Blender',bpy.app.version_string,'ready')" 2>/dev/null | tail -1; ls tex | wc -l
