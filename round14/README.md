# Round 14: five multicopter stunts

Five shorts about what a normal multicopter can and can't do: a windmill, a frisbee spin, a brake test, ten parachutes and a flock of sheep. Same realistic look as rounds 11 and 12.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature | Short script | Flight |
|---|---|---|---|---|
| 1 | Through a spinning windmill at 20, 40, 60, 80 and 130 rpm | GUIDED position, velocity and acceleration targets, then `BRAKE` | `shorts/windmill.js` | `flights/fly_windmill.py` |
| 2 | Can a drone fly like a frisbee? | GUIDED with a yaw rate up to 1440 deg/s, crash check | `shorts/spin.js` | `flights/fly_spin.py` |
| 3 | 25, 50 and 100 km/h against a tower of 55 glasses | `BRAKE` mode | `shorts/brake.js` | `flights/fly_brake.py` |
| 4 | Ten eggs, ten parachutes, seven splats | Parachute check (`CHUTE_*`) | `shorts/chute.js` | `flights/chute_odds.py` |
| 5 | A drone herds 40 sheep | GUIDED position targets | `shorts/sheep.js` | `flights/fly_sheep.py`, `flights/flock.py` |

## What came out

- **Windmill:** 12 m/s through the gap, 3 ms from plan at 20, 40, 60 and 80 rpm. At 130 the gap is gone before the drone is through
- **Spin:** this quad tops out at about 380 deg/s. Up to there the line stays within 15 cm. Asked for 1440 it can't stay level, and the crash check disarms it 3 m up
- **Brake:** 5.4 m from 25 km/h, 16.7 m from 50, 59 m from 100
- **Sheep:** 39 of 40 in the pen after 1:34, on the second try. The stubborn one takes another 55 s

### The parachute check

One motor dies at 25 m, 20 times. With stock 4.7.3 the parachute opened 5 times out of 20. `Copter::parachute_check()` in `ArduCopter/crash_check.cpp` runs at the main loop rate (400 times a second here) and starts over whenever

```
baro_alt_m >= baro_alt_start_m
```

but the altitude it compares only changed about 10 times a second in my logs. So right after it starts counting it sees the same number again, takes that for "not falling" and starts over. With `>` in place of `>=` (`flights/parachute_check_fix.patch`) it opened 20 times out of 20, about 1.3 s after the failure.

`CHUTE_CRT_SINK` releases on sink rate instead and is off by default. This is only tested in SITL, on one airframe.

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. `lib/sim.py` has the helpers, on top of `lib10/`
- `data/` the exported tracks (50 Hz position, attitude and a few log channels) and the flock, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer. `w14.js` has the new things of this round: windmill, sheep, fences and gate, parachute, eggs, glasses, light trails. The other `w12*.js` files come from round 12
- `music/` one track per short, written in code and cut to the shots
- `tools/` export a run, make the textures, mix and encode

## Run it

Needs Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont (`SF2` if yours isn't in `/usr/share/sounds/sf3`), and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 800 MB to engine/tex
./pv.sh sheep hook3,care1         # two stills
./rn.sh sheep 3                   # the whole short, out/sheep.mp4
```

No GPU needed, but it's slow without one: about an hour per short on 4 CPU cores.

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`). `python flights/fly_brake.py`, then `python tools/export.py brake`. Two are special:

- **Parachutes:** apply `flights/parachute_drag.patch` first, so an open parachute slows the drone down in SITL. `python flights/chute_odds.py 0 10 stock`, then apply `parachute_check_fix.patch`, rebuild and run it again with `fixed`. `python tools/exodds.py odds_stock0` exports them
- **Sheep:** the flock runs next to SITL and writes `runs/sheep/flock.json`. `python tools/flat_flock.py` turns it into `data/sheep_flock.json`

## What's staged

- **Windmill:** it isn't in the simulator. Its angle is worked out from the clock. The hit at 130 rpm is a push and a twist (`SIM_SHOVE_*`, `SIM_TWIST_*`) for 0.15 s when the sail gets there. How the drone recovers is real.
- **Spin:** light trails, and the bounce after it hits the ground.
- **Brake:** the glasses aren't in the simulator, so the drone flies on as if nothing was there. The table, the glasses and how they break are drawn.
- **Parachutes:** ten flights one after the other, shown side by side, turned a little and starting a little apart. Eggs, splats and bounces are drawn, and which eggs survive is a guess from the landing speed (5 m/s with a parachute, 13 without).
- **Sheep:** a flock after Strömbom et al. 2014, "Solving the shepherding problem: heuristics for herding autonomous, interacting agents". The sheep react to the drone's position in SITL, nobody drew their paths. One is set to be hard to scare. The gate that swings shut is animated.
- **All of them:** the aircraft are often drawn bigger than life so you can see them on a phone, and some parts are sped up or slowed down.

Simulation only. No real vehicle has flown any of this.
