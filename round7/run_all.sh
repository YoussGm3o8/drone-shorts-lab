#!/usr/bin/env bash
# The exact flights behind the 10 round 7 shorts. Each one starts Gazebo + ArduCopter SITL, flies, and writes
# runs/<scenario>_<variant>/poses.csv (Gazebo poses every 10 ms) and mav_d0.jsonl (MAVLink telemetry).
# Run them one at a time: they share ports and the models folder.
set -e
cd "$(dirname "$0")"
python fly.py bird sparrow; python fly.py bird pigeon; python fly.py bird goose   # 30 g, 450 g, 3.5 kg at 14 m/s
python fly.py tug 30v45 30 45          # ATC_ANGLE_MAX 30 vs 45 on a 4 m rope
python fly.py drop auto                # 1 kg released in GUIDED
python fly.py drop manual              # 1 kg released in STABILIZE, throttle frozen at hover
python fly.py heavy 0 0; python fly.py heavy 15 1.5; python fly.py heavy 25 2.5
python fly.py baro baro                # SIM_BARO_DRIFT 0.6 m/s, baro height
python fly.py baro gps                 # same drift, EK3_SRC1_POSZ 3 (GPS height)
python fly.py compass wrong            # compass turned 180 deg, GSF on (default)
python fly.py compass nogsf            # compass turned 180 deg, GSF off
python fly.py race 3                   # ATC_ANGLE_MAX 30 / 45 / 60, full forward stick in ALT_HOLD
python fly.py hill fixed               # 12 m above takeoff
python fly.py hill terrain             # 12 m above ground with a MAVLink rangefinder
python fly.py roof 10 10; python fly.py roof 25 25; python fly.py roof 35 35
python fly.py wire hit; python fly.py wire clear
