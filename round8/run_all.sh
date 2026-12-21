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
python3 swarm/fly_swarm.py naive    # short 6: stock RTL for everyone
python3 swarm/fly_swarm.py crth     # short 6: collective return home
# short 7 needs ARDUPILOT_DIR pointing at a SITL build of kwakurichter/ardupilot_gsoc, branch feature/AP_SwarmMesh
python3 swarmnet/fly_mesh.py flood  # every drone streams position and status: the mesh floods
python3 swarmnet/fly_mesh.py noff   # quiet followers, velocity feed-forward switched off in the script
python3 swarmnet/fly_mesh.py ff     # quiet followers, his swarm_follower.lua as written
# short 8 needs the 12-motor SITL frame: cd $ARDUPILOT_DIR && git apply <this folder>/thrusters/octa_quad_lat.patch && ./waf copter
python3 thrusters/gusts.py              # writes thrusters/gusts.json (same gusts for every run)
python3 thrusters/fly_wind.py tilt      # tilt only, best calm gain (KP 1.3)
python3 thrusters/fly_wind.py tilt_hi   # tilt only, KP 2.5: rocks
python3 thrusters/fly_wind.py split     # frequency split, side thrusters (KP 6)
python3 thrusters/analyze_wind.py tilt tilt_hi split
python3 aero/fly_aero.py airshow       # short 9: plane_aerobatics.lua flies Schedules/AirShow.txt in ArduPlane SITL (plane-3d)
python3 aero/analyze_aero.py airshow   # short 9: splits the log into tricks, writes series.npz and tricks.json
# short 10 needs a SITL build of ArduPlane with PR #32070 on top (four commits by rubenp02):
#   git -C $ARDUPILOT_DIR worktree add /root/ap_lacc -b lacc && cd /root/ap_lacc
#   git fetch https://github.com/ArduPilot/ardupilot pull/32070/head && git cherry-pick <the PR's 4 commits>
#   git submodule update --init --recursive && ./waf configure --board sitl && ./waf plane
# fly_lacc.py reads LACC_AP (not ARDUPILOT_DIR, which the env script points at the stock build)
LACC_AP=/root/ap_lacc python3 lacc/fly_lacc.py off        # NAVL1_LACC_K_TC 0: the stock bank formula
LACC_AP=/root/ap_lacc INST=1 python3 lacc/fly_lacc.py on  # NAVL1_LACC_K_TC 4: the PR learns K
python3 lacc/analyze_lacc.py off; python3 lacc/analyze_lacc.py on
