#!/bin/bash
# Offline satellite map for Mission Planner, taken from GitHub (no map server needed).
# Image: NAIP aerial photo of the UC Berkeley campus, 0.6 m per pixel (USDA, public domain),
# from github.com/opengeos/data (MIT). Mission Planner then shows it as the "Custom" map.
# SITL home on Memorial Glade: --home 37.87319,-122.25939,90,0
set -e
WORK=${WORK:-$HOME/maps}; mkdir -p "$WORK" && cd "$WORK"
[ -d opengeos-data ] || git clone -q --filter=blob:none --no-checkout --depth 1 https://github.com/opengeos/data.git opengeos-data
(cd opengeos-data && git checkout HEAD -- naip/campus.tif)
python3 -m venv venv && venv/bin/pip -q install rasterio pillow numpy mercantile
MPC="$HOME/.local/share/Mission Planner/gmapcache/TileDBv3/en/Custom"   # Linux path; on Windows use Mission Planner's gmapcache folder
venv/bin/python -I "$(dirname "$(readlink -f "$0")")/../tools/geotiff_to_mp_tiles.py" opengeos-data/naip/campus.tif "$MPC" 12 19
echo "Done. In Mission Planner pick the map type 'Custom'."
