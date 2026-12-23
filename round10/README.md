# Round 10: ArduPilot game shows

Ten shorts where the drone plays a game: darts, limbo, keepy-uppy, a race with power-ups, a robot dog agility show, a quiz about beeps. Same toy look as round 9, with a new renderer, characters, crowds and a different world for each one.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. The show around it is staged, and the list of what is staged is further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | Drone darts: GPS against a camera | Precision landing by Randy Mackay (2015) | `shorts/darts.js` | `flights/fly_darts.py` |
| 2 | Power-up race: one setting changed per drone | S-curve paths by Leonard Hall (2020) | `shorts/race.js` | `flights/fly_powerups.py` |
| 3 | 28 keepy-ups with a trampoline and a fan | GUIDED position, velocity and acceleration targets | `shorts/juggle.js` | `flights/fly_juggle.py` |
| 4 | Limbo, 1 cm to spare | Surface distance and rangefinder code by Matt Kear and Randy Mackay | `shorts/limbo.js` | `flights/fly_limbo.py` |
| 5 | Hold your hat: 30 or 60 degrees of lean in a storm | Loiter and attitude control by Leonard Hall and Randy Mackay | `shorts/hurricane.js` | `flights/fly_wind.py` |
| 6 | The upside down lawn mower | Inverted helicopter flight by Andrew Tridgell (2017), in auto missions by Bill Geyer (2024) | `shorts/mower.js` | `flights/fly_mow.py` |
| 7 | Lost in the candy forest: RTL or SmartRTL | SmartRTL by Sebastian Quilter (2017) | `shorts/crumbs.js` | `flights/fly_srtl.py` |
| 8 | Robot dog agility show | Rover driving `flights/dogwalk.lua`, based on `quadruped.lua`; that and the walking robot simulation by Ashvath (2020), PyBullet examples by Andrew Tridgell (2020) | `shorts/dog.js` | `flights/fly_dog.py` |
| 9 | Pirate drone against a GPS jammer | `copter-deadreckon-home.lua` by Randy Mackay (2022) | `shorts/blind.js` | `flights/fly_blind.py` |
| 10 | Do you speak drone? | Tone alarm by Randy Mackay (2013) and Jonathan Challinger, throw mode by Paul Riseborough (2015), lost drone alarm by svefro and Randy Mackay (2015) | `shorts/quiz.js` | `flights/fly_beeps.py` |

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. `run_all.sh` has the exact commands
- `data/` the exported tracks (50 Hz positions, attitudes and a few log channels), so you can render without flying anything
- `shorts/` one file per short: world, shots, cameras, characters, captions and sound cues, all driven by the track
- `engine/` the renderer: `core.js` (three.js stage, soft shadows, ambient occlusion, glow, antialiasing), `world.js` (skies, clouds, trees, water), `toys.js` (vehicles, people, animals), `geo.js` / `kit.js` (rounded shapes, instancing), `ui.js` (captions, tags, scoreboards inside the Shorts safe area), `render.mjs` (headless Chromium, one image per frame)
- `music/` one composed track per short, following the cuts. `lib10/sfx.py` is the synth and the sound effects, `lib10/mml.py` plays ArduPilot's own tune strings
- `lib10/sim.py` SITL helpers, `lib10/dogsim.py` the dog's physics, `lib10/dogbot.py` its body
- `tools/` export a run, mix and encode

## Run it

Needs what [round 9](../round9#setup) needs (Python packages, ffmpeg, the M PLUS Rounded font), plus `soundfile`, and `pybullet` if you want to walk the dog again. The music uses the MuseScore General soundfont, set `SF2` if yours is somewhere else.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable
export WII_CHROME=$PWD/chrome-headless-shell/<platform>/chrome-headless-shell-<platform>/chrome-headless-shell
./render.sh limbo 3
```

That writes `out/limbo.mp4`. No GPU needed. It takes about 25 minutes on 4 CPU cores, with 3 pages rendering at once.

## What's staged

- **Darts:** the GPS errors are random draws, the same three for both rounds. The beacon sensor is SITL's simulated one.
- **Race:** the five laps were flown one at a time and lined up at the start.
- **Keepy-uppy:** the ball is calculated by the flight script from the drone's live position, speed and lean. It doesn't push back on the drone.
- **Limbo:** the bar that gets hit falls by animation. SITL doesn't model ground effect, which would make 29 cm harder for real.
- **Hold your hat:** the two drones were flown separately. The farm, the roof and the twister are animated, only the wind on the drones is simulated.
- **Mower:** the grass is cut where the rotor's path goes over it, it's not physics. The gnome stands beside the flown line, with the cut in its hat at the rotor's height.
- **Candy forest:** the forest is drawn around the real path. RTL really does fly through where the tower stands, the crash itself is animated.
- **Robot dog:** the walking and the ball hits are PyBullet physics. The turtle, the judges and the dog's head and tail are animated. The first version used `quadruped.lua` with its spider-like robot, and the feet slid about 11.6 m for every metre walked. This one has legs under the body, soft paws and its own walking script, and slides about 0.4 m per metre. The ball speeds are picked so it can take them: with harder throws it fell over in some runs.
- **Blindfolded:** GPS is switched off with a simulator parameter, no jamming is modelled. The kraken is animated.
- **Quiz:** the throw and the low battery landing are one flight. Buzz isn't an ArduPilot developer.

Simulation only. Nothing here has been flown on a real aircraft.
