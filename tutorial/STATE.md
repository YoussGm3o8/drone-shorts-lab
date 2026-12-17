# Where the Gazebo + SITL tutorial stopped (Dec 17, 2026, about 11 PM Toronto)

## Done
- Gazebo Harmonic built from source into /opt/gz (`scripts/build_gazebo_harmonic_opt.sh`).
- ardupilot_gazebo plugin built against it (`scripts/build_ardupilot_gazebo_plugin.sh`).
- ArduPilot SITL: copter and plane built on screen (recordings ch2a, ch2b, ch8a).
- Mission Planner cloned and built on Linux with its own `Linux/build.sh`, runs under Mono (recordings mpa, mpb). HUD works.
- Hexa X model (`scripts/make_multirotor.py`, `models/hexa_orange`, `params/hexa.parm`): armed in GUIDED, climbed to 10 m and held.
- Tiltrotor QuadPlane (`scripts/make_tiltrotor.py`, `models/tiltrotor`, `params/tiltrotor.parm`): VTOL takeoff, transition, full fixed-wing mission, VTOL landing, all in AUTO. `test/tilt_run.sh` reruns it.
  - Fixes that made it fly: CG moved to wing level (x 0.02, z 0.06), faster smaller props (1100 rad/s, area 0.002, cp 0.12), Q_TILT_MAX 30, V-tail incidence a0 -0.06, ruddervator cl -3.
  - Still to tune: elevator sits near full up in cruise, a few transition re-starts in turns.

## Known blockers
- Mission Planner satellite map tiles are blocked by this machine's network, so the map shows errors. Ask Youssef: allow the tile hosts or accept a plain map.
- Showing "Claude designs the tiltrotor" on screen: a nested Claude session can't be recorded here. Options: he records his own prompt, or use this project's real chat and the generated files.

## The commenter's real ask (follow-up reply, Dec 17)
"the basics on how to run it and connect it to ardupilot, connecting a camera, or just for visual flight to see how the drone reacts to different values"
So tomorrow the plan gets re-centered on:
1. Running Gazebo + SITL smoothly (the common reasons it lags or won't connect).
2. Connecting it to ArduPilot (plugin, JSON, env vars) and Mission Planner.
3. Adding a camera and seeing the video stream.
4. Visual flights: change a parameter, fly, see the difference.
Custom airframe and tiltrotor become the later "bonus" part.

## Next, in order
1. Update the plan doc around the commenter's ask.
2. Record chapter 1 Gazebo source build as user pilot (hours of CPU, sped up in the edit).
3. Record plugin build, first flight, camera, parameter demos, hexa, Mission Planner connect, tiltrotor.
4. Screen capture of the Gazebo GUI and Mission Planner on Xvfb.
5. 16:9 edit with captions and voiceover gaps, voiceover script, title, description, chapters, pinned comment, viewer reply.
6. No upload and no comment reply without Youssef's yes.

## Rebuilding from scratch
`scripts/build_ardupilot_sitl.sh`, `scripts/build_gazebo_harmonic_opt.sh`, `scripts/build_ardupilot_gazebo_plugin.sh`, `scripts/build_mission_planner_linux.sh`, then `source test/env.sh`.
Big builds are not in git; these scripts rebuild them.
