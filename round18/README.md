# Round 18: multicopters doing things they shouldn't

Five shorts in the realistic look of rounds 11 to 16: a drone that balances a broom, one that does the tablecloth trick, one that catches a falling egg, one stuck in an elevator, and one that plays Beethoven with its motors.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. This time the drone meets something in each short (a stick, a rope, an egg, a moving floor), so the vehicle isn't SITL's own model. `lib/phys.py` is a small rigid body quad connected through ArduPilot's JSON interface, and `lib/quadp.py` adds the stick, the cloth, the egg and the elevator to it.

| # | Short | How it's flown | Short script | Flight |
|---|---|---|---|---|
| 1 | Can a drone balance a broom? | An LQR outside ArduPilot turns the lean of the stick into attitude targets, 100 times a second, in GUIDED | `shorts/broom.js` | `flights/fly_broom.py` |
| 2 | Can a drone do the tablecloth trick? | A 5 m rope from the drone to the cloth, attitude and thrust targets in GUIDED | `shorts/cloth.js` | `flights/fly_cloth.py`, `tools/dishes.py`, `tools/clothsim.py` |
| 3 | Can a drone catch a falling egg? | Falls with the egg, then brakes. Attitude and thrust targets in GUIDED | `shorts/egg.js` | `flights/fly_egg.py` |
| 4 | What happens if a drone hovers in an elevator? | ALT_HOLD, with and without surface tracking on a range finder (`SURFTRAK_MODE`) | `shorts/lift.js` | `flights/fly_lift.py` |
| 5 | Can a drone play music with its motors? | A Lua script (`flights/sing.lua`) changes how much each motor of an octocopter adds to the lift, note by note | `shorts/song.js` | `flights/fly_song.py` |

Credit: ArduPilot developers. The tune is Ode to Joy by Beethoven.

## What's in here

- `flights/` starts SITL, flies and leaves `runs/<tag>/flight.BIN`. How to call each script is in its first lines
- `lib/` the physics of the drone and the thing it meets, and `stick.py`, which works out the balancing gains
- `data/` the exported tracks, so you can render without flying anything
- `shorts/` one file per short: shots, cameras, captions and sound cues, all driven by the track
- `engine/` the three.js renderer from round 12. New this round: `w18.js` (broom, sticks, dining table, elevator, props) and `w18b.js` (the stage)
- `music/` one track per short, written in code and cut to the shots. `song.py` makes the motor sound from the logged motor speeds
- `tools/` export a run, make the textures, mix and encode. `dishes.py` (PyBullet) slides the dishes, `clothsim.py` folds the cloth

## Run it

Same setup as [round 12](../round12#run-it): Node, Python with `numpy scipy soundfile pillow scikit-image pymavlink`, ffmpeg, fluidsynth, the MuseScore General soundfont and the Inter font. `dishes.py` also needs `pybullet`.

```
npm install
npx @puppeteer/browsers install chrome-headless-shell@stable --path chrome
. ./env.sh
./tools/bake_textures.sh          # once, slow, writes about 420 MB to engine/tex
./pv.sh broom hook1,ride2         # two stills
./rn.sh broom 3                   # the whole short, out/broom.mp4
```

To fly them again you need ArduPilot 4.7.3 built for SITL (`ARDUPILOT_DIR`).

- **Sticks:** broom 1.4 m, baguette 0.65 m, wooden spoon 0.32 m, pencil 0.18 m
- **Song:** the tune is flown with `SIM_SPEEDUP` at 0.25. On a busy computer at full speed the Lua script fell up to 0.3 s behind
- **Elevator:** the second range finder of the JSON interface didn't show up where I expected in 4.7.3, `rng_2` is the key that worked for me (see `extra` in the `Lift` class)

## What's staged

- **Broom:** the balancing code gets the exact lean of the stick, a real drone would need a camera or a sensor for that. The tennis balls are drawn, the hit itself is a small push given to the stick in the simulator. The four sticks falling off the table are a separate calculation from a 4 degree lean, in slow motion.
- **Tablecloth:** in the flight the cloth is one weight with friction (0.22 against the dishes). Its folds and how each dish slides, tips and breaks are worked out afterwards from the logged pull.
- **Egg:** a 57 g weight with air drag that breaks when the pan pushes with more than 40 newtons. The hen, the crane, the splats and the stove are drawn. The drone knows exactly where the egg is.
- **Elevator:** the air moves with the cabin and the barometer reads the true height. The drone's slow sideways drift is taken out in the laser shot. The building, the man and the landing at the end are drawn.
- **Song:** no microphone in a simulator, so the motor sound is made from the logged speeds, two pushes of air per turn. The motors that do the opposite are turned down a lot in the mix and the orchestra is added. The drones are drawn 1.35 to 1.6 times bigger in the wide shots.
- **All of them:** some parts are slowed down.

Simulation only. No real drone has done any of this.
