# Round 9: ten ArduPilot vehicles and modes, in a toy world

Ten shorts, each on one thing ArduPilot does that most people haven't seen: a helicopter landing with a dead engine, a crop sprayer that does the field by itself, two path planners in a hedge maze, a sailboat, a blimp that swims, a balance bot, a tiltrotor, an ROV that follows the sea floor, a glider that finds thermals, and a glider dropped from a weather balloon at 18 km.

Every flight is real ArduPilot 4.7.3 SITL. What changed from round 8 is the drawing: instead of Gazebo, the logged positions and attitudes are drawn with three.js in headless Chromium, in a soft, toy-like style (original models, scenery and music, nothing copied from any game). It is much faster (about 0.13 s per frame on 4 CPUs, no GPU) and every pose still comes straight from the flight log.

| # | Short | ArduPilot feature and credit | Script | Flight |
|---|---|---|---|---|
| 1 | The engine dies at 150 m. ArduPilot lands it anyway | Heli autorotation, AC_Autorotation by Matt Kear (GSoC 2019), reworked by Leonard Hall | `shorts/r9_02_autorot.py` | `flights/fly_autorot.py` |
| 2 | Fly one row by hand, ArduPilot sprays the field | ZigZag mode by CAO Muqing (2018), ZigZag Auto by Tatsuya Yamaguchi (2020), AC_Sprayer by Randy Mackay (2013) | `shorts/r9_06_zigzag.py` | `flights/fly_zigzag.py` |
| 3 | Same maze, two planners | Dijkstra and BendyRuler object avoidance by Randy Mackay (2019) | `shorts/r9_10_maze.py` | `flights/fly_maze.py` (maze in `flights/maze.py`) |
| 4 | A sailboat can't sail into the wind, so it tacks | Sailboat support by Peter Hall, simulator by Randy Mackay (2018) | `shorts/r9_03_sailboat.py` | `flights/fly_sailboat.py` |
| 5 | A blimp with no propellers | Blimp firmware and simulator by Michelle Rossouw (2021) | `shorts/r9_05_blimp.py` | `flights/fly_blimp.py` |
| 6 | To speed up, a balance bot falls forward first | Balance bot by Ebin Philip (GSoC 2018) | `shorts/r9_07_balancebot.py` | `flights/fly_balancebot.py` |
| 7 | A drone that turns into a plane mid-air | Tiltrotor support in ArduPlane by Andrew Tridgell (2016) | `shorts/r9_08_tiltrotor.py` | `flights/fly_tiltrotor.py` |
| 8 | A blind ROV that feels the floor with sonar | ArduSub by Rustom Jehangir, SURFTRAK by Clyde McQueen (2024), sea floor test script by Peter Mullen | `shorts/r9_09_sub.py` | `flights/fly_sub.py` |
| 9 | A glider that climbs with its motor off | Soaring and thermal estimator by Samuel Tabor | `shorts/r9_04_soaring.py` | `flights/fly_soaring.py` |
| 10 | Dropped from 18 km with no pilot | Glider pullup by Andrew Tridgell, SITL glider by Andrew Tridgell and George Zogopoulos | `shorts/r9_01_balloon.py` | `TAG=balloon_18000 flights/fly_balloon.py 18000` |

The script numbers don't match the order the shorts came out in. `r9_02_autorot_gz.py`, `r9_06_zigzag_gz.py` and `r9_10_maze_gz.py` are the first versions, drawn in Gazebo, kept for comparison. `fly_tailsitter.py` and `fly_deepstall.py` are subjects I tried and dropped (see below).

## What's in here

- `flights/` one script per flight. Each starts SITL (`lib9/sitl.py`), sets parameters, flies the mission and leaves `runs/<tag>/flight.BIN`. `run_all.sh` has the exact commands
- `shorts/` one script per short: plans the shots from the log, renders, draws the UI, writes the music, encodes. `python shorts/r9_XX.py` for the video, `PREVIEW=f1,f2 CONTACT=f1,f2 python shorts/r9_XX.py` for a contact sheet of a few frames
- `wii/` the renderer: `wii.js` (three.js scene: sky that darkens with height, curved patchwork Earth, mown lawn, instanced trees and clouds, toon-ish materials, blob shadows), `page.html`, `render.mjs` (serves the scene to headless Chromium, writes one JPEG per frame)
- `lib9/` the Python side: `logtrack.py` (reads the DataFlash log, caches it), `s9.py` (runs, shots, timelines, 3D tags and lines), `wii.py` (scene spec, render call, the soft upscale), `wiiui.py` (the UI: gauges, pills, captions, code cards, safe-area check), `rig.py` / `sdfmesh.py` / `toys.py` / `vehicles.py` (the stylized models, built from signed distance fields)
- `tools/lineup.py` all the models in a row, for checking them

It reuses round 8's kit, music and compositing code from `../round8/lib`. Logs, meshes and renders are not in the repo (several GB). Run `run_all.sh`, then the short scripts.

## Setup

ArduPilot built for SITL (`./waf copter plane rover sub blimp`, set `ARDUPILOT_DIR`), Python 3 with

```
pymavlink numpy scipy pillow pycairo mido scikit-image
```

and Node 20 or newer:

```
cd wii && npm install
npx @puppeteer/browsers install chrome-headless-shell@stable
export WII_CHROME=$PWD/chrome-headless-shell/<platform>/chrome-headless-shell-<platform>/chrome-headless-shell
```

plus `ffmpeg`, `fluidsynth` + `fluid-soundfont-gm`, and the M PLUS Rounded 1c font (Bold, ExtraBold, Black, Medium from github.com/google/fonts, folder `ofl/mplusrounded1c`, SIL Open Font License) in `~/.fonts`. Chromium draws WebGL with SwiftShader, so no GPU or X display is needed. `WII_WORKERS` sets how many pages render at once.

## Things that changed or surprised me

- Parachute was the first idea for short 6, but SITL's parachute has no drag yet (the code says so), so the short would have been fake. A copter tailsitter came next and wouldn't take off cleanly in SITL, so it became the ZigZag sprayer.
- Deep stall landing was dropped too: the SITL plane has no deep-stall aerodynamics, it just glides on and touches down about 320 m past the landing point. The tiltrotor replaced it.
- The autorotation in 4.7.3 has no flare. It touches down at about 7.6 m/s, and the short says so.
- ZigZag: save point B first, then fly the row, then save A. `mode_zigzag.cpp` starts Auto from A by default, so the other order wastes the first line.
- Dijkstra and fences: hedges drawn as exclusion polygons that touch the outer fence give "could not find path". One inclusion polygon (like the autotest) works, but each hedge has to be thicker than about 0.71 x `OA_MARGIN_MAX`, or the margin point at the hedge's end lands in the next corridor and is dropped.
- The balloon goes to 18 km, not 30 km: the climb alone is 53 minutes of sim time at 18 km. The sim keeps the line attached until the balloon has slowed down after the cut command, about 2 s later, and stops the glider dead the moment it touches the ground.
- `logarithmicDepthBuffer` does nothing for a custom sky shader: with a 900 km far plane the sky sphere got clipped into black shards. The sky now draws first with depth test off. And a lawn with `hmax 0` divides by zero and comes out black, so use 0.01.

Simulation only. Nothing here has been flown on a real aircraft.
