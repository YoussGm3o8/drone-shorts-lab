# drone-shorts-lab

The experimental code behind my drone YouTube Shorts: small simulation setups that aren't part of [NOMAD](https://github.com/McGill-Aerial-Design/NOMAD) or [ArduMorph](https://github.com/YoussGm3o8/ArduMorph).

Everything here is real ArduPilot SITL flying. Rounds 6 to 8 are drawn in Gazebo Harmonic, round 9 draws the logged flights with three.js. Nothing is animated by hand, and every number in a video is computed from the run's own logs.

| Folder | Shorts |
|---|---|
| [round6](round6) | Landing on a moving truck, fake GPS into a tree, head on with ADS-B avoidance, swinging load, THROW mode |
| [round7](round7) | Goose strike, tug of war, payload drop, overloaded drone, barometer drift, backwards compass, lean race, hill, roof landing, power line |
| [round8](round8) | ArduPilot DevCon 2026 projects: freestyle Lua flips, Ice-Dart iceberg landing, car landing, two-drone beam lift, VTOL ship landing, 25-drone swarm, drone mesh, side thrusters, airshow, L1 PR |
| [round9](round9) | Autorotation, ZigZag sprayer, maze planners, sailboat, blimp, balance bot, tiltrotor, ROV sea floor tracking, thermal soaring, balloon drop from 18 km |

Each round has its own README with setup steps, and each scenario folder explains what the script does and what it showed.

Simulation only. None of this has been flown on a real aircraft.
