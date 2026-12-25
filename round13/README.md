# Round 13: five plane shorts

Five ArduPlane shorts in the realistic look of rounds 11 and 12: a full glass of juice in a barrel roll, a wasp in the airspeed tube, a deepstall landing in a pool, crosswind landings, and a dead engine 1.3 km from the beach.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature | Short script | Flight | Runs used |
|---|---|---|---|---|---|
| 1 | Roll without spilling the juice | Lua rate and throttle targets, `flights/lua/water.lua` | `shorts/water.js` | `flights/fly_water.py` | b0, b1, b3 |
| 2 | Wasp in the airspeed tube | `ARSPD_OPTIONS`, `AHRS_OPTIONS` | `shorts/wasp.js` | `flights/fly_wasp.py` | w0, w1, w2 |
| 3 | Landing in a pool | Deepstall, `LAND_TYPE` 1 and `LAND_DS_*` | `shorts/pool.js` | `flights/fly_pool.py` | q0, r1, r5 |
| 4 | Landing sideways | AUTO landing in a crosswind, L1 navigation | `shorts/crab.js` | `flights/fly_crab.py` | n0, c8, c12, c14, n14 |
| 5 | Best glide speed | `AIRSPEED_CRUISE` with the engine failed | `shorts/glide.js` | `flights/fly_glide.py` | g9, g11, g18, k11, k18 |

## What came out

| Short | Result |
|---|---|
| Glass | A plain roll goes to -0.3 g upside down. One barrel roll stays between 0.7 and 2.7 g, three in a row between 0.5 and 3.2 g |
| Wasp | With the checks off, the blocked sensor reads 25 to 31 m/s while the plane does 7 to 11. With them on, ArduPlane drops the sensor and keeps flying |
| Pool | Misses the middle by 33 m on stock settings, 5 m with the measured fall speed, 0.9 m after tuning the approach |
| Crosswind | 24 degrees of crab at 8 m/s of wind, 34 at 12 m/s. At 14 m/s it touches down 8.5 m off the line. Into the same wind, it lands at 0.5 m/s |
| Glide | From 67.5 m up: 396 m at 9 m/s, 1352 m at 11, 703 m at 18. Into a 9 m/s wind: 315 m at 11, 366 m at 18 |

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. `lib/sim.py` has the helpers, on top of round 9's `lib9`
- `flights/deep.json` and `flights/slim.json` are the two simulated planes: one with more drag and a gentle early stall for the deepstall, one slippery one for the glide
- `data/` the exported tracks (50 Hz position, attitude and a few log channels), so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer, same as round 12. The new things are in `w13.js` (glass, juice), `w13b.js` (wasp, mud, tube), `w13c.js` (pool, duck) and `w13d.js` (umbrella, deck chair, palm, sharks). `r13.js` has the HUD bits the five share
- `music/` one track per short, written in code and cut to the shots
- `tools/` export a run, make the textures, mix, encode and check

## Run it

Needs Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont (`SF2` if yours isn't in `/usr/share/sounds/sf3`), and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh glide thumb               # one still
./rn.sh glide 3 --force           # the whole short, out/glide.mp4
```

No GPU needed, but it's slow without one: close to an hour per short on 4 CPU cores.

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`). Then, from this folder:

```
. ./env.sh
python flights/fly_water.py b0 1 1 3 5           # plain roll
python flights/fly_water.py b1 2 1 3 30          # one barrel roll
python flights/fly_water.py b3 2 3 3 34 land     # three in a row, then a landing
python flights/fly_wasp.py w0 11 --clean         # no wasp
python flights/fly_wasp.py w1 0 AHRS_OPTIONS=4   # wasp, checks off
python flights/fly_wasp.py w2 11                 # wasp, stock settings
python flights/fly_pool.py q0 3
python flights/fly_pool.py r1 3 LAND_DS_V_DWN=6.7 LAND_DS_V_FWD=3.4
python flights/fly_pool.py r5 3 LAND_DS_V_DWN=6.7 LAND_DS_V_FWD=3.4 LAND_DS_SLOPE_B=3 LAND_DS_APP_EXT=150 LAND_DS_L1=18
python flights/fly_crab.py n0 0 0                # also c8 8 270, c14 14 270, n14 14 0
python flights/fly_crab.py c12 12 270 LAND_FLARE_ALT=1.5 LAND_FLARE_SEC=1
python flights/fly_glide.py g9 9 0               # also g11 11 0, g18 18 0, k11 11 9, k18 18 9
python tools/export.py <tag> --ch SIM2.As=as RCOU.C1=ail RCOU.C2=ele RCOU.C3=thr RCOU.C4=rud
```

The glass also needs `IMU.AccX=ax IMU.AccY=ay IMU.AccZ=az`, and the wasp needs `ARSP.Airspeed=sen`. You can add a start and end time after the tag to cut the track.

Exact numbers move a little from run to run.

## What's staged

- **Glass:** the glass, the juice and the drops are drawn. The surface tilts like a damped pendulum pushed by the logged accelerometer, it isn't a full fluid simulation. The glass is full again at the start of each trick and of the landing.
- **Wasp:** the wasp, the mud and the cover are drawn. The blockage is the tube's front pressure frozen at ground level (`SIM_ARSPD_FAILP`). The race shot puts two separate flights side by side, only their heights are compared.
- **Pool:** the pool, the water, the duck and the splash are drawn. The simulated ground is hard, so everything after touchdown is animated.
- **Crosswind:** the umbrella, the deck chair, the leaves and the dust are drawn. The wind is steady, no gusts. The 12 m/s flight uses a shorter flare than the others. The landing into the wind is its own flight, moved so it touches down on the middle of the runway.
- **Glide:** the beach, the sea and the sharks are drawn, and the splashes and the floating are animated. Five separate flights. In the headwind round the plane starts 340 m from the beach instead of 1330.
- **All of them:** the plane is often drawn bigger than life so you can see it on a phone, and some shots are sped up or slowed down.

Simulation only. No real plane has flown any of this.
