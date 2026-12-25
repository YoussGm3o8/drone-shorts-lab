# Round 16: ArduMorph designs and dev conference topics

Five shorts in the realistic look of rounds 11 and 12: 100 drones with their motors in random places, a plane that switches its own engines off, a drone fooled by a train, a jump jet that takes a bow, and three planes against a mountain that's too steep.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | 100 drones, motors in random places | ArduCopter's Lua motor mixer, tunes by [ArduMorph](https://github.com/YoussGm3o8/ArduMorph) | `shorts/random.js` | `flights/rnd_gen.py`, `fly_rnd.py`, `rnd_pack.py` |
| 2 | This plane switches its own engines off | `SLT_Transition` in `quadplane.cpp` with a bicopter tiltrotor, tune by ArduMorph | `shorts/engoff.js` | `flights/fly_engoff.py` |
| 3 | My drone thinks it's standing still | Optical flow and EKF source switching. Inspired by [Randy Mackay's high altitude optical flow demo](https://www.youtube.com/watch?v=sGBvKbglpco) (DevCon 2025) | `shorts/train.js` | `flights/fly_train.py` |
| 4 | This jet takes a bow | Tilting quadplane, tune by ArduMorph from `specs/jet.toml`. Inspired by [Eric Maglio's F35 demo](https://www.youtube.com/watch?v=VAgk2Z3x5NE) (DevCon 2025, day 1) | `shorts/jet.js` | `flights/fly_jet.py` |
| 5 | 3 planes, one mountain that's too steep | `TECS_SPDWEIGHT`. Inspired by [George Zogopoulos's TECS talk](https://www.youtube.com/watch?v=J__Ytg8XNAI) (DevCon 2025) | `shorts/tecs.js` | `flights/fly_tecs.py` |

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. `am.py` and `amx.py` fly ArduMorph specs, `lib/sim.py` has the helpers for the stock vehicles
- `data/` the exported tracks (position, attitude and a few log channels), so you can render without flying anything. `rnd.json` holds all 200 random drone flights
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer from round 12. The `*16.js` files are the new things of this round: random drones, tiltrotor, train, jump jet, mountain
- `music/` one track per short, written in code and cut to the shots
- `tools/` export a run, make the textures, mix and encode

## Run it

Same setup as [round 12](../round12#run-it): Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh random hook1,wave1        # two stills
./rn.sh random 3                  # the whole short, out/random.mp4
```

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`) and, for shorts 1, 2 and 4, an ArduMorph clone in `ARDUMORPH` (run those with `./amrun.sh`).

- **Random drones:** `rnd_gen.py 112` makes the layouts, `fly_rnd.py` flies each one with stock gains and with ArduMorph's, `rnd_pack.py` puts them in `data/rnd.json`. 105 layouts were needed for 100 drones, ArduMorph refused 5 of them
- **Engines off:** `fix` needs an ArduPlane built with `flights/bicopter_tilt_fix.patch`. It's my own local change, it isn't in ArduPilot
- **Mountain:** `fly_tecs.py t0 0 straight`, `t2 2 straight`, `tc 1 circle`

## What's staged

- **Random drones:** 200 separate flights replayed together, so the drones can't see or hit each other. In the crowd they're all drawn at about the same size, the real ones go from 0.1 to 19 kg. The two that flip in close-up are drawn about twice as big. "In place" means within 2 m of its spot sideways and 2.4 m in height. The stock runs have the right motor mixer and only the tune is stock. ArduMorph's tunes were tested on a simulator model built from the same spec, so 95 out of 100 is a simulation score.
- **Engines off:** two separate flights side by side at the end. The code on screen is simplified.
- **Train:** SITL has no train. The camera and rangefinder messages are worked out from the drone's true motion minus the train's. The train is drawn.
- **Jump jet:** the five small quads in the audience and how they blow over. The jet is my own design.
- **Mountain:** SITL has no mountain, so it's drawn, and so are the two crashes. The real flights went on past that point. Throttle is capped at 52 percent on all three.
- **All of them:** the aircraft are often drawn bigger than life so you can see them on a phone, and some parts are sped up or slowed down.

Simulation only. No real vehicle has flown any of this, or an ArduMorph tune.
