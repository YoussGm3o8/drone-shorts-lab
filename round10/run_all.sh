#!/bin/bash
# Fly everything again and export the tracks. The exports are already in data/, so you only need this to change a flight.
set -e; cd "$(dirname "$0")"; X="python tools/export.py"; F="python flights"
# 1 darts: throw number, camera off/on
for k in 0 2 4; do $F/fly_darts.py $k 0; $F/fly_darts.py $k 1; $X dart${k}g; $X dart${k}p; done
# 2 power-up race: stock, jerk, acceleration, speed, everything
for k in 0 1 2 3 4; do $F/fly_powerups.py $k; $X lap$k; done
# 3 keepy-uppy: see the docstring for the arguments. The ball is chaotic, so your run will not give 28 again. data/juggle.json is the one in the video
# python flights/fly_juggle.py juggle SEED INSTANCE && python tools/juggle_export.py juggle
# 4 limbo: all rounds, then rounds 4 to 6 again with a better height trim
$F/fly_limbo.py limbo; $F/fly_limbo.py limboE R4,R5,R6; $X limbo; $X limboE
# 5 hurricane: lean limit, wind steps in m/s
$F/fly_wind.py 30 3,6,9,12,15; $F/fly_wind.py 60 3,6,9,12,15,18,21,24; $X wind30; $X wind60
# 6 upside down mower
$F/fly_mow.py; $X mow
# 7 candy forest
$F/fly_srtl.py rtl; $F/fly_srtl.py srtl; $X rtl; $X srtl
# 8 robot dog (needs pybullet)
$F/fly_dog.py dog3 1; python tools/dog_export.py dog3 48
# 9 blindfolded: wind m/s, wind from, instance, tag
$F/fly_blind.py 0 0 5 blindA; $F/fly_blind.py 7 100 6 blindB; $X blindA; $X blindB
# 10 quiz
$F/fly_beeps.py; $X beeps # the tunes in data/tunes.json come from lib10/mml.py
