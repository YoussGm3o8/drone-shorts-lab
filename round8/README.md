# Round 8: ArduPilot DevCon 2026 projects

Ten shorts, each on one real ArduPilot project: DevCon 2026 talks and work, GSoC, and one open PR, flown in SITL and explained with 3D renders and 2D animations. See [../GUIDE.md](../GUIDE.md) for how everything is made.

| # | Short | Project and credit | Script | Flight |
|---|---|---|---|---|
| 1 | A Lua script flies a freestyle routine | Andy Piper, "Learning to Fly Freestyle" / "Copter Scripted Acrobatics". Flips by ArduPilot's `Flip_Mode.lua` | `shorts/s01_show.py` (v1: `s01_tricks.py`) | `fly.py show` |
| 2 | Landing on a 60 degree iceberg | Ice-Dart gear: Isaac Tunney, Prof. Alexis Lussier Desbiens, Université de Sherbrooke | `shorts/s02_dart.py` (v1: `s02_iceberg.py`) | `fly.py iceberg rigid`, `fly.py iceberg dart5` |
| 3 | Landing on a car at 110 km/h | DART: Isaac Tunney, John Bass, Prof. Alexis Lussier Desbiens, "High-Speed Landing Design" | `shorts/s03_dart.py` (v1: `s03_car.py`) | `fly.py car_dart dart / early / late` |
| 4 | Two drones carry one beam | Leonard Hall, Freespace Operations, Follow mode work in ArduPilot 4.7 | `shorts/s04_lift.py` | `fly.py lift turn`, `fly.py lift turn_raw` |
| 5 | VTOL landing on a moving ship | Phuc Nguyen, Youngjong Park, Marine Drone Tech, "Autonomous VTOL Ship Landing", with ArduPilot's `plane_ship_landing.lua` | `shorts/s05_ship.py` | `ship/fly_ship.py c` |
| 6 | 25 drones fly home without colliding | Tamás Nepusz, Skybrush, collective return home | `shorts/s06_swarm.py` | `swarm/fly_swarm.py naive`, `swarm/fly_swarm.py crth` |
| 7 | 12 drones follow one over a drone-to-drone mesh | Kwaku Richter (uOttawa MEng), ArduSwarm and AP_SwarmMesh, GSoC 2026 with ArduPilot, mentors Nate Mailhot and Asif Khan, PR #33881. Flown on his branch with his `swarm_follower.lua` | `shorts/s07_mesh.py` | `swarmnet/fly_mesh.py flood / noff / ff` |
| 8 | Side thrusters keep a power-line drone steady in gusts | Marc-Antoine Leclerc, with David Rancourt and Alexis Lussier Desbiens, Université de Sherbrooke: "Multirotor UAS Wind Disturbances Rejection Using Dedicated Lateral Thrusters with Frequency-Split Control" (VFS Forum 81, 2025) and his DevCon 2026 talk. Drone modelled on NADILE (Hydro-Québec / Sherbrooke). My SITL re-implementation, not their code | `shorts/s08_thrusters.py` | `thrusters/fly_wind.py tilt / tilt_hi / split` |
| 9 | A Lua script flies a 3 minute airshow | ArduPilot's `plane_aerobatics.lua` applet by Matthew Hampsey, Andy Palmer and Andrew Tridgell, with controller help from Paul Riseborough and testing by Henry Wurzburg (DevCon 2026 aerobatics work). Flown unmodified with its `AirShow.txt` schedule | `shorts/s09_aero.py` (music `shorts/s09_music.py`) | `aero/fly_aero.py airshow`, `aero/analyze_aero.py airshow` |
| 10 | Told to fly a 70 m circle, it flies 83 m | PR #32070 "AP_L1_Control: add lateral acceleration feedback" by Rubén Pérez Alonso (rubenp02), open. Flown as ArduPlane 4.7.3 plus the PR's four commits, default SITL plane, `NAVL1_LACC_K_TC` 0 vs 4 | `shorts/s10_lacc.py` (music `shorts/s10_music.py`) | `lacc/fly_lacc.py off`, `lacc/fly_lacc.py on`, `lacc/analyze_lacc.py` |


## What's in here

- `fly.py` the copter flights, one function per scenario. `python fly.py <scenario> [variant]` writes `runs/<name>/` (poses.csv, mav_*.jsonl, events.json)
- `ship/fly_ship.py` the ArduPlane ship landing: quadplane SITL physics, `SIM_SHIP`, the real applet, MDT-style throttle stages by RC override. `ship/ana.py` prints the track in the ship's frame
- `swarm/` short 6: 25 SITL copters with a Skybrush-style collective return home (`fly_swarm.py`, `analyse.py`)
- `swarmnet/` short 7: 13 copters on Kwaku Richter's AP_SwarmMesh SITL build. `fly_mesh.py` flies his leader-follower test, `sniff_mesh.py` records every mesh packet off the SITL multicast group, `analyze.py` reads both
- `thrusters/` short 8: a 12-motor SITL frame (`octa_quad_lat.patch` adds `octa-quad-lat` to `libraries/SITL/SIM_Frame.cpp`, `nadile.json` places the four side thrusters and sets mass, drag and inertia), `gusts.py` (the deterministic gust table), `split.lua.in` (the lateral controller: tilt only, or frequency split to the side thrusters, and it writes the gusts into `SIM_WIND_SPD`), `fly_wind.py`, `analyze_wind.py`
- `aero/` short 9: `fly_aero.py` flies `plane_aerobatics.lua` with the AirShow schedule in ArduPlane SITL, `analyze_aero.py` splits the log into tricks
- `lacc/` short 10: `fly_lacc.py off|on` flies the same loiter and zig-zag mission on ArduPlane 4.7.3 plus PR #32070 with the feedback off and on, `analyze_lacc.py` measures every lap from the log and the PR's RLAG messages
- `run_all.sh` the exact flight commands used
- `scenarios/` Lua scripts and parameter files (`Flip_Mode.lua` is ArduPilot's own example, `show.lua` and `tricks.lua` are mine)
- `shorts/` one script per short: plans the shots, renders, draws the explainers, composes the music, encodes. `python shorts/sNN.py` for the full video, `PREVIEW=f1,f2 python shorts/sNN.py check f1 f2` for a contact sheet
- `lib/` the harness: `sim.py` (worlds, gz sim, SITL), `am.py` (ArduMorph airframes), `mav.py`, `kit.py` (shots, render, overlays, finish), `look.py` (sky, haze, grade, painted ground), `seapaint.py` (the animated sea and wake foam for short 5), `looks.py` / `qplane.py` / `icegear.py` (render meshes), `*panels.py` (2D explainers), `icephys.py` (my planar touchdown model for the Ice-Dart leg), `music.py`, `comp.py` and `fx.py` (sound and overlays), `shipdata.py` (reads the ship log)
- `plugin/` the Gazebo Director system plugin (pose recording, replay, pose streaming over UDP)
- `assets/` generated textures and meshes, with their generators in `assets/gen/`

Flight logs (`runs/`), renders and outputs are not in the repo because they're several GB. Re-run `run_all.sh` to get them.

Simulation only. Nothing here has been flown on a real aircraft, and the team projects are recreated from their talks, papers and posts, not from their code, except where ArduPilot's own scripts are named. Shorts 7 and 10 are the exceptions: short 7 runs Kwaku Richter's own branch and follower script, short 10 runs Rubén Pérez Alonso's PR commits.
