#!/usr/bin/env bash
# The exact runs behind the 5 round 6 shorts. Each one starts Gazebo + ArduCopter SITL, flies, and writes
# runs/<name>/poses.csv (Gazebo poses every 10 ms) and runs/<name>/mav_d0.jsonl (MAVLink telemetry).
set -e
S="$(cd "$(dirname "$0")" && pwd)/scenarios"
python "$S/truck_landing/truck.py" track 8              # truck at 8 m/s (28.8 km/h)
python "$S/gps_spoof/gps_spoof.py" jump                 # fake GPS: 40 m step
python "$S/gps_spoof/gps_spoof.py" drag                 # fake GPS: 1 m/s drag
python "$S/midair/midair.py" 0 0.1                      # head on, no avoidance
python "$S/midair/midair.py" 1 0.1 "$S/../params/avoid.parm"   # head on, ADS-B avoidance on
python "$S/swinging_load/swinging_load.py" def 10 2.5 1 # default:    WP_SPD 10, WP_ACC 2.5, WP_JERK 1
python "$S/swinging_load/swinging_load.py" agg 15 6 10  # aggressive: WP_SPD 15, WP_ACC 6,   WP_JERK 10
python "$S/swinging_load/swinging_load.py" gen 5 1 1    # gentle:     WP_SPD 5,  WP_ACC 1,   WP_JERK 1
python "$S/throw/throw.py" easy 75 14 0                 # easy toss: 75 N up, 14 N forward for 0.25 s
python "$S/throw/throw.py" spin 75 10 1.2               # tumbling toss: 75 N up, 10 N forward, 1.2 / 0.6 N m roll / pitch torque
