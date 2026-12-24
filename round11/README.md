# Round 11: less toy, more ArduPilot demo

Ten shorts that look like a flight test instead of a game show: real sky light, grass, gravel, a HUD with the numbers from the log. Four of them are about [ArduMorph](https://github.com/YoussGm3o8/ArduMorph), five come from talks at the ArduPilot developer conference 2025.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What is staged is listed further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | A wing bolted on at 45 degrees | Tailsitters in ArduPlane by Andrew Tridgell (2017), tuned by ArduMorph | `shorts/wing45.js` | `flights/fly_wing45.py` |
| 2 | 32 motors, how many can die? | 32 motor support by Peter Barker, talk by Matt Kear and Peter Hall (2025) | `shorts/motors32.js` | `flights/fly_m32.py` |
| 3 | It hovers perfectly, then it crashes | `ardumorph calibrate` finds the balance point in the hover log | `shorts/biplane.js` | `flights/fly_tandem.py` |
| 4 | Two rotors, zero tail | Dual rotor helicopters by Fredrik Hedberg, tuned by ArduMorph | `shorts/theli.js` | `flights/fly_theli.py` |
| 5 | One mission, five planes | Plane Follow by Tim Tuxworth, demo flown by Dan Moss and Matt Kear (2025) | `shorts/follow.js` | `flights/fly_follow.py` |
| 6 | Acro in a box with invisible walls | Idea from Andy Piper's talk on acro fencing (2025), script here: `flights/lua/acro_box.lua` | `shorts/acro.js` | `flights/fly_acro.py` |
| 7 | My computer designed this plane | `ardumorph design --plane` | `shorts/design.js` | `flights/fly_design.py` |
| 8 | Coffee from 10 metres | `plane_package_place.lua` by Andrew Tridgell (2023), Manna talk by Charlie Burge and Dan Moss (2025) | `shorts/coffee.js` | `flights/fly_place.py` |
| 9 | I asked for a circle | Position offsets by Randy Mackay (2024), script here: `flights/lua/spiro.lua` | `shorts/spiro.js` | `flights/fly_spiro.py` |
| 10 | 100 drones fly as one giant drone | Drone show talk by Ben Pickard and Tamas Nepusz (2025), script here: `flights/lua/show.lua` | `shorts/show.js` | `flights/fly_show.py`, paths in `flights/show_plan.py` |

## What's in here

- `flights/` starts SITL, flies and leaves the log in `runs/`. `run_all.sh` has the exact commands. `am.py` is the part that talks to ArduMorph
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the renderer: `core.js` (three.js stage, light from the sky, shadows, bloom, antialiasing), `skyfn.js` and `bake.mjs` (the sky and the plants are computed once and saved), `field.js` (airfield, grass, runway, trees), `garden.js`, `craft.js` / `craft2.js` (the aircraft), `gcs.js` (HUD, captions, plots inside the Shorts safe area), `lights.js` (light show), `render.mjs` (headless Chromium, one image per frame)
- `music/` one composed track per short, following the cuts
- `lib10/` the synth and the SITL helpers
- `tools/` textures, exports, mix and encode, `chk.sh` for a contact sheet of a finished video

## Run it

Needs what [round 9](../round9#setup) needs (Python packages, ffmpeg, the M PLUS Rounded font), plus `soundfile` and the MuseScore General soundfont (set `SF2` if yours is somewhere else).

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable
export WII_CHROME=$PWD/chrome-headless-shell/<platform>/chrome-headless-shell-<platform>/chrome-headless-shell
./setup.sh
./render.sh spiro 3
```

`setup.sh` makes the textures (about 420 MB, not in git). `render.sh` writes `out/spiro.mp4`. No GPU needed, but it's slow: about 50 minutes per short on 4 CPU cores.

## What's staged

- **All of them:** the airfield, the garden and the aircraft models are drawn. The aircraft are simulated, none of them exists.
- **Wing at 45 degrees:** the wing sits a bit lower on the drawing than in the spec.
- **32 motors:** a Lua script stops the motors. The ring layout is my own drawing, in the simulator all 8 motors of a corner sit at the same spot.
- **Biplane:** the ArduMorph text is shortened on screen, `(...)` marks where. The pieces after the crash are animated.
- **Tandem helicopter:** the rotor lean is drawn 4 times bigger in the turning shot, and the screen says so.
- **Plane Follow:** the planes are drawn 1.7 times bigger, 2.6 times in the shot where they line up, 5 times in the thumbnail. They share one simulated MAVLink link that never drops a message.
- **Acro box:** the wall is drawn and the drone is 1.5 times bigger. The pilot is a script. One of the 10 saves went 0.6 m past the line. Only tested in SITL, don't fly it on a real drone.
- **Designed plane:** the wheels are mine, ArduMorph assumes a hand launch. One lap is reused for the long wait, with the clock, distance and battery of the real 76 minute log. ESC and battery losses are not counted.
- **Coffee:** the cup, the splash and the garden are animated. The fall time is free fall from the logged height. It isn't Manna's drone.
- **Flower:** the drone is drawn 9 to 17 times bigger in the time lapses. The trail follows the log, the stem and the face are drawn on top.
- **Light show:** the 100 drones were flown a few at a time and lined up on the same clock. 90% of the time a drone is within half a metre of its path, the worst moment is 4.4 m off, and the closest two get is 2.3 m. The light colours, field lights and town are drawn. Played faster than real time.

The grass and gravel start from the CC0 photos that ship with scikit-image.

Simulation only. Nothing here has been flown on a real aircraft.
