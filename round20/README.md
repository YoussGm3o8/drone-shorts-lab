# Round 20: ArduMorph designs and dev conference topics

Five shorts in the realistic look of rounds 11 to 16: 26 drones shaped like letters, a drag race between a sofa, a piano and a bathtub, a drone that folds to get through a gap, a jet boat that does a backflip at 200 mph, and 12 boats doing synchronized swimming.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | Which letter can't fly? | ArduCopter's Lua motor mixer, layouts and tunes by [ArduMorph](https://github.com/YoussGm3o8/ArduMorph) | `shorts/letters.js` | `flights/let_gen.py`, `let_i.py`, `fly_let.py`, `let_pack.py` |
| 2 | Sofa, piano, bathtub: which is fastest? | ArduCopter octaquad in ALT_HOLD and BRAKE, tunes by ArduMorph | `shorts/sofa.js` | `flights/sofa.py` |
| 3 | 67 cm drone, 29 cm gap | ArduMorph tunes at 8 arm angles, blended in flight by a Lua script | `shorts/fold.js` | `flights/fold.py` |
| 4 | Why do fast boats do a backflip? | ArduRover with hydrofoils driven from Lua. Inspired by [Peter Hall's talk on the Thrust WSH record attempt](https://www.youtube.com/watch?v=rpAW9BMKeDw) (DevCon 2026) | `shorts/jetboat.js` | `flights/jetboat.py`, `flights/lua/foils.lua` |
| 5 | Can 12 boats do synchronized swimming? | ArduRover omni boats, own Lua for a fixed heading. Inspired by [Drone Japan's water surface drone show talk](https://www.youtube.com/watch?v=zhELCuUP4E4) (DevCon 2026) | `shorts/ballet.js` | `flights/ballet.py`, `flights/choreo.py`, `flights/lua/swan.lua` |

## What's in here

- `flights/` starts SITL, flies and leaves a run in `runs/<tag>/`. `am.py` flies ArduMorph specs, `lib/sim.py` has the helpers for the stock vehicles
- `lib/phys.py` runs your own physics next to SITL through its JSON interface. `lib/jetboat.py` is the hydroplane with its foils, `lib/swanboat.py` the 12 pool boats, which can bump into each other
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `shorts/loops.js` the captions of the last three shorts, written as open and close loops: each line answers the one before it or asks the next question, and one question stays open until the end
- `engine/` the three.js renderer. The `*20.js` files are new: letter drones, flying furniture, folding drone, lake and jet boat, pool and swimmers
- `music/` one track per short, written in code and cut to the shots. The sofa race is Joplin's The Entertainer, the folding drone Greensleeves, the jet boat Flight of the Bumblebee, the ballet Dance of the Little Swans, all old enough to be public domain
- `tools/` export a run, make the textures, mix and encode. `recap.mjs` puts the captions of `loops.js` on frames that were rendered with `--nocap`, so a new wording doesn't need a new render

## Run it

Same setup as [round 12](../round12#run-it): Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont and the Inter font.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh ballet ring1,fin2         # two stills
./rn.sh ballet 3                  # the whole short, out/ballet.mp4
```

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`) and, for shorts 1 to 3, an ArduMorph clone in `ARDUMORPH` (run those with `./amrun.sh`).

- **Letters:** `let_gen.py`, then `let_i.py`, then `fly_let.py ABC...`, then `let_pack.py`
- **Furniture:** `sofa.py sofa bath piano`
- **Folding drone:** `fold.py hover`, `fold.py gaps`, `fold.py dash`
- **Jet boat:** `jetboat.py jbB 0 <gust> 0 <instance>` without foils, `jetboat.py jbA 1 <gust> <cut> <instance>` with them, then `tools/exphys.py`
- **Ballet:** `ballet.py bs stock 120` and `ballet.py bw swan 100`, then `tools/exballet.py`

## Things I ran into

- **The I:** ArduMorph refuses to tune it, since "the motor layout cannot control roll, pitch, yaw and thrust independently". To get something to fly, its mixer is made with the motors 1 mm off the line, and then it's flown with them exactly on the line.
- **Drag in ArduMorph's simulator:** its own test plant slows every craft the same way (`LINEAR_DRAG` in `ardumorph/sitl.py`) and doesn't use `body_drag_area_m2` for craft with no wing. With that, the race would only be about weight. `flights/sofa.py` puts real quadratic drag in its place.
- **Range finders over JSON:** in ArduPilot 4.7.3 the loop in `SIM_JSON.cpp` that copies `rng_1` to `rng_6` looks at the wrong bits, so the first three never arrive. I send the value as `rng_4` too and use `RNGFND4`.
- **Jet boat:** the foils only hold it with `INS_GYRO_FILTER` at 60 Hz. At the default the filter's delay is enough to make it porpoise.
- **GUIDED on 12 boats:** each autopilot measures positions from where it started, so everyone gets the same dance minus their own start.

## What's staged

- **Letters:** 26 separate flights replayed together, so the drones can't touch each other. The second I, with two bars, is a 27th drone. F and J hold their spot for about 17 seconds and then get wobbly, and the short uses the part before that. The fall is in slow motion.
- **Furniture:** three separate flights replayed side by side. The weights and drag areas are my estimates for a normal sofa, a cast iron tub and an upright piano, plus the same 92 kg of motors, frame and battery on each.
- **Folding drone:** the walls, banners and suits of armour are only drawn, there's no collision in the simulation. What counts is how much width the drone really used in the flight, 27.7 cm for the 29 cm gap. That's the third of four tries with different noise and one of the four would have clipped the wall. Three flights are cut together. Where the props overlap, the lower one loses up to 25 percent of its thrust, that's my own assumption.
- **Jet boat:** my own water and air physics, not a CFD model, and the foils ignore cavitation, which is a big problem on the real one. The gust is staged. The spray, the ducks and the way the driver leaves the boat are drawn. A good part is in slow motion.
- **Ballet:** my own boat physics. The bumps in the first try come out of it, up to 470 N. The dance runs on stock ArduRover plus my Lua script, not on the code from the talk. The shot with one boat that slides from side to side, the caps, the foam, the fountains and the judges are drawn.

Simulation only. No real vehicle has flown any of this, or an ArduMorph tune.
