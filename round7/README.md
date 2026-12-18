# Round 7: bird strike, tug of war, payload drop, overload, baro drift, backwards compass, lean race, hill, roof landing, power line

Every flight in these ten shorts is ArduCopter 4.7.3 SITL flying a Gazebo Harmonic quad (`iris_with_ardupilot` from ardupilot_gazebo) over the JSON interface, in lockstep. ArduPilot does all the flying. The scripts only build the world, start everything, and send the same MAVLink commands a ground station or companion computer would. Faults come from ArduPilot's own SIM parameters (`SIM_BARO_DRIFT`, `SIM_MAG1_ORIENT`) or from real Gazebo physics (birds, ropes, payloads, roofs, wires).

## What's in here

- `fly.py` all ten flights, one function each. `python fly.py <scenario> <variant> [args]`
- `run_all.sh` the exact commands used for every run in the videos
- `scenarios/` one README per short: what the flight does and what it showed
- `lib/sim.py` builds the world SDF, starts `gz sim` and the SITL instances, records poses
- `lib/r7.py` the round 7 props: bird ball, rope between two drones, drop and fixed payloads, hill mesh, house with a sloped roof, power line
- `lib/mav.py` small pymavlink wrapper. `lib/*.parm` the parameter files (`real.parm` forces EKF3, `mag180.parm` the backwards compass, `nogsf.parm` GSF off, `rfnd.parm` the MAVLink rangefinder)
- `plugin/` the Gazebo "Director" system plugin: records poses, holds and launches the bird, releases the payload, streams a model's pose over UDP
- `video/` how the shorts are made: each `s_*.py` replays the recorded poses in a render-only Gazebo world, works out every on-screen number from the logs (`facts()`), and composites captions, panels, music and sound. `video/thumbs.py` makes the thumbnails
- `assets/` textures and meshes for the renders, with the scripts that made them in `assets/gen/`

Sound effects are not in the repo (`assets/sfx/` is ignored, they come from a library I can't redistribute). Drop any WAVs with the same names in there, or the videos render without them. The music bed is generated in code (`lib/fx.py`).

## Setup

Same as [round6](../round6): Gazebo Harmonic, ArduPilot built for SITL (`ARDUPILOT_DIR`), ardupilot_gazebo built (`ARDUPILOT_GAZEBO_DIR`), the plugin built (`cd plugin && mkdir build && cd build && cmake .. && make`), and Python 3 with `pymavlink numpy lxml`. The videos also need `scipy Pillow soundfile`, `ffmpeg` and the Inter font.

Then run any line from `run_all.sh`. Output lands in `runs/<scenario>_<variant>/`.

## Things to know

- ArduPilot 4.7 renamed the WPNAV speed params: it's `WP_SPD`, `WP_SPD_UP`, `WP_SPD_DN`, `WP_ACC`, `WP_ACC_Z` now, in m/s.
- The tug of war runs slowly (two drones on one rope), so the EKF can take minutes of wall time to be ready.
- The hill rangefinder is fed by the script from the true Gazebo pose over UDP, standing in for a real downward LiDAR.
- The bird is a ball with the right mass and size, launched by the plugin. The bird mesh you see is drawn over it.

Simulation only. Nothing here has been flown on a real aircraft.
