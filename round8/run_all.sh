#!/bin/bash
# Exact flight commands used for the round 8 shorts. Run from this folder with ARDUPILOT_DIR,
# ARDUPILOT_GAZEBO_DIR and AM_OUT set and an X display (DISPLAY=:99) running.
set -e
python3 fly.py show                 # short 1 v2: freestyle routine, flips by Flip_Mode.lua
python3 fly.py tricks               # short 1 v1
python3 fly.py iceberg rigid        # short 2: rigid legs slide off
python3 fly.py iceberg dart5        # short 2 v3: washer-stack legs fold flat, reverse thrust push
python3 fly.py car_dart dart        # short 3 v2: lands on the car at 110 km/h
python3 fly.py car_dart early       # short 3: levels too early
python3 fly.py car_dart late        # short 3: levels too late
python3 fly.py lift turn            # short 4: follower with shaping
python3 fly.py lift turn_raw        # short 4: follower without shaping
python3 ship/fly_ship.py c          # short 5: plane_ship_landing.lua on a 5 m/s ship
