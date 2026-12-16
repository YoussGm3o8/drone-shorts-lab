# Round 6: truck landing, GPS spoof, midair, swinging load, throw

Every flight in these five shorts is ArduCopter 4.7.3 SITL flying a Gazebo Harmonic quad (the stock `iris_with_ardupilot` model from ardupilot_gazebo) over the JSON interface, in lockstep. ArduPilot does all the flying. The scripts here only build the world, start everything, and send the same MAVLink commands a ground station or companion computer would.

## What's in here

- `scenarios/` one folder per short, each with its own README
  - `truck_landing/` landing on a moving truck (my GUIDED chase loop)
  - `gps_spoof/` fake GPS through ArduPilot's own `SIM_GPS1_GLTCH_Y`
  - `midair/` two drones head on, each fed the other as `ADSB_VEHICLE`
  - `swinging_load/` 0.35 kg box on a 3 m line, three waypoint tunes
  - `throw/` THROW mode, thrown by a 0.25 s push in Gazebo
- `params/avoid.parm` the avoidance settings for the midair run, `params/no_avoid.parm` the baseline
- `lib/sim.py` builds the world SDF, starts `gz sim` and the SITL instances, records poses
- `lib/mav.py` small pymavlink wrapper (modes, arming, GUIDED position/velocity targets)
- `lib/real.parm` loaded on top of ArduPilot's `copter.parm` + `gazebo-iris.parm` defaults (forces EKF3)
- `plugin/` a small Gazebo system plugin ("Director"): records poses, drives the truck at a set speed and sends its position over UDP, applies the throw push
- `run_all.sh` the exact commands used for every run in the videos
- `analysis/` quick scripts that print tilt, swing angle and gap between drones straight from `poses.csv`
- `video/` how the shorts are made: each `s_*.py` replays the recorded poses in a render-only Gazebo world, works out every on-screen number from the logs (`facts()`), and composites captions and panels. `lib/render.py`, `lib/comp.py` and `lib/logs.py` are the helpers. Needs `scipy`, `Pillow`, `ffmpeg` and the Inter font.
- `assets/` ground, road and building textures and tree meshes for the renders, with the scripts that generated them in `assets/gen/`

## Setup

1. Gazebo Harmonic (gz-sim 8). Set `GZ_PREFIX` if it isn't in `/opt/gz`.
2. ArduPilot, built for SITL: `./waf configure --board sitl && ./waf copter`. Point `ARDUPILOT_DIR` at it.
3. ardupilot_gazebo, built. Point `ARDUPILOT_GAZEBO_DIR` at it.
4. Build the plugin: `cd plugin && mkdir build && cd build && cmake .. && make`
5. Python 3 with `pymavlink numpy lxml`.

Then run any line from `run_all.sh` (run it from anywhere). Output lands in `runs/<name>/`: `poses.csv` (Gazebo poses every 10 ms), `mav_d0.jsonl` (telemetry), `world.sdf`, and the SITL and Gazebo logs.

## Things to know

- The truck is kinematic (driven at a set speed by the plugin). Its position goes to the landing script at 50 Hz over UDP, standing in for a GPS beacon on the truck. The script disarms on touchdown.
- In the spoof runs the fake offset is written to `SIM_GPS1_GLTCH_Y` 10 times a second: a 40 m step 3 s in (`jump`), or a 1 m/s ramp (`drag`). Default EKF3 settings, one GPS.
- In the midair runs ADS-B is simulated: the script reads each drone's `GLOBAL_POSITION_INT` and sends it to the other one as `ADSB_VEHICLE`. Both are in GUIDED, and the script re-sends the GUIDED target once a drone is back in GUIDED after avoiding.
- The swinging load is a rigid 3 m line with ball joints at both ends. The drone's controller is not told about the load.
- The throw is a force and torque applied to the drone's base link for 0.25 s while it sits armed in THROW mode with default THROW settings.
- Trees in the spoof run are collision shapes matching what you see in the video.

Simulation only. Nothing here has been flown on a real aircraft.
