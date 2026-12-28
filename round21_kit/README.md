# Round 21 kit

A path tracer (Blender's Cycles, run from python, no GPU) in place of the three.js engine, plus captions, colour and sound. Read `playbook.md` first: it says what a short has to do, this file says how to draw it.

- `r21/` the code. `world.py` sky and ground, `places.py` ready places, `craft.py` a worn quad, `old.py` vehicles from older rounds, `fx.py` dust, debris, rain, spray, sparks, tyre marks, `film.py` the driver, `post.py` colour and captions, `sound.py` sound and music
- `example.py` two shots that use most of it. Copy it to start a short
- `models/` vehicles saved from the older rounds: plane, vtol, theli (tandem heli), heli, jumpjet, car, buggy, tractor, workboat, hydro (foil boat), rov, penguin, freight. `old.load('models/plane.json')` finds the packed `.gz` by itself. The repo has only car, plane and workboat, the shared folder has all
- `tools/getmodel.mjs` saves any other vehicle from an older round, `tools/export.py` turns a flight log into a track
- `looks.jpg` the places and vehicles

## Set up

```
cp -r /mnt/project-files/shorts/round21_kit ~/k21 && cd ~/k21     # or the repo's round21_kit folder
bash setup.sh && . ./env.sh                                       # packages, Blender, textures
$PY example.py still 0.7,1.8                                      # two pictures in out/example/
```

Work on the local disk, copy back only finished files. ArduPilot and the flight helpers are the same as in rounds 12 to 20 (`round12_kit/setup/2_ardupilot.sh`, `round18/lib`, `round18/flights/fly_egg.py` is a good one to copy).

## From flight log to mp4

1. **Fly** in SITL as before, then `$PY tools/export.py <tag>` reads `runs/<tag>/flight.BIN` and writes `data/<tag>.json`: place, attitude and any log channel at 50 Hz.
2. **Write `<short>.py`** from `example.py`. `T=Track('data/x.json')` gives `T.pos(t)`, `T.quat(t)`, `T.vel(t)`, `T.get('m1',t)`, `T.mark('text')`. A `@F.scene('name')` function builds a place once. A `@F.shot(seconds,'name')` function gets the time inside the shot and moves things and the camera. It must work from the time alone, frames are not drawn in order.
3. **Look:** `$PY x.py still 1.2,4.5` (full look with captions, 12 s each, run two at a time), then `$PY x.py sheet 24` for the whole short on one page. Do both before a full render. On that page, check that you can see the subject in every single picture: in the pilot a pile of boxes hid the drone for a whole shot until the camera moved.
4. **Render:** `$PY x.py render` in the background. One worker with all cores is as fast as several. It skips frames that exist, so a stopped render carries on. To redo a shot, delete its frames in `out/x/frames/`.
5. **Sound:** `F.sound=fn`, see the end of `example.py`. `$PY x.py sound` makes only the wav, in seconds.
6. **Finish:** `$PY x.py finish` grades, writes captions, mixes, and leaves `out/x/x.mp4` (1080x1920, 30 fps, about -13.5 LUFS). Captions, numbers, exposure, colour and sound change without a new render: edit and run `finish` again. `$PY x.py look 3.2` shows a finished frame.

Speed on 4 cores: about 5 s per frame at the standard size (576x1024 drawn, then sharpened up to 1080x1920), up to 7 with lots of water, glass or people-high grass right at the lens. A 20 s short is 600 frames. Keep the total short, that is what the playbook wants too. For one close hero shot use `F.shot(...,spp=10)`. `Film(size=(720,1280),spp=8)` doubles the time and is hard to tell apart on a phone.

## Places

`places.airstrip(sun=(150,14),clouds='golden',wet=0)`, `desert()`, `snowfield()`, `street(night=True,wet=.6)`, `hall()`, `sea()`, storm is `airstrip(sun=(150,40),clouds='storm',wet=.6,sun_e=.4)` with `fx.Fall('rain')`. Build your own from `world.sky`, `world.plane`, `mats.ground(kind)` with asphalt, concrete, dirt, sand, snow, rock, plaster. Call `world.haze(900)` last, it fades far things into the sky and does most of the work for depth. At night or indoors give it a dark `color`.

`clouds`: golden, fair, high, storm. A low sun from the side, or behind the camera's shoulder, shows the subject best on a phone. Behind the subject is pretty, but a dark drone goes black. When a scene is filmed from two sides, build it twice with the sun moved (`pilot/walls.py` has three copies of one place), nobody notices. Put the camera low, near the ground, with something close to the lens.

## Vehicles

`craft.quad()` is new and stands up to close shots. It's dark, so on a phone it turns into a silhouette. `craft.shell(q,number='07')` right after it adds a bright orange cover and coloured arms, that's what the pilot (`pilot/walls.py`) uses. The rest come from the older engine and get real materials, chipped edges and dust on the way:

```
P=old.load('models/plane.json'); P.pose(pos,quat,[prop angles in rad]); P.move(ail=.2,ele=-.1,rud=0); P.part['spin0']
```

Another one from the repo (needs `npm i three puppeteer-core` and a Chrome, `NODE_MODULES` and `WII_CHROME` point to them):

```
node tools/getmodel.mjs <repo>/round20 craft2.js 'plane({a:"#2c6e8f",tag:"YG"})' models/plane2.json --probe 'ail:set(.3)' 'ele:set(0,.3)' 'rud:set(0,0,.3)'
```

For the bear cars (`buggy`, `heli`, `tractor`) run `tools/fitbear.py` after it. The bear was too tall: its ears and headset went through the buggy's roof and the helicopter's glass. The models in the shared folder are already fixed.

A probe is any call on the old model. Blender learns which parts it moves and `P.move()` repeats it. Parts the old code keeps in a named field come out in `P.part`.

New models: `geo.Builder` has box, cyl, lathe, loft, tube, plate, text with real bevels. Bevels and wear are what make things look real. Use `mats.paint(name,colour,rough,wear=,dust=,size=)`, not flat colours.

## Effects

All from the time alone, so set them up in the scene and call `.at(t)` in the shot.

- `fx.Dust(name,colour).add(t0,place,speed,n,spread,size=(start,end),life,a=)` dust, smoke, mist, snow. Painted in after the render with the right depth, nearly free. Keep `a` low (.15 to .3) and use more puffs
- `fx.Debris(name,'brick_bit').add(...)`, `fx.sparks()`, `fx.spray()` loose pieces that bounce
- `fx.Bits(...)` hundreds of pieces whose places you give (from a physics run)
- `fx.Marks(name,points,times)` tyre or scrape mark that grows
- `cam(eye,at,fov,focus=,fstop=,t=t,held=1,hits=[(time,strength)])` hand-held camera that gets knocked

## Sound

Motors follow the logged speed: `m.motors(ts,rps,gain,pan)`. `m.hit('glass'|'box'|'brick'|'wood'|'metal'|'thud'|'crash'|'splash'|'paper'|'boom',t)`, `m.whoosh`, `m.riser`, `m.air`, `m.rain`, `m.thunder`. `m.music(drop,hush=(a,b),hits=[...],mood='tense'|'epic'|'bright'|'spooky'|'sneaky')` builds, goes silent in the hush and lands on b.

## Traps

- Hide things for a cut with `show(obj,False)`, but don't move an object across the picture between shots of one scene without a cut: motion blur asks for the time just before and after each frame
- Real motion blur needs real speed: a propeller posed with its true turns gives a soft disc by itself. Give spin angles from `T.angle('rps1',t)` or `2*pi*rps*t`
- Water: use `places.sea()` or `places.Water`. It is fixed in place and moves by time alone. Never slide it along with the boat, that is the twitching he complained about twice. Waves very close to the lens go soft, keep the camera a metre or more up
- Captions stay inside y 270 to 1430, and x up to 925 below y 900. `F.text` and `F.number` already do. Leave the middle of the picture to the subject
- A white or yellow thing in low sun burns out: lower the exposure, `F.shot(...,exposure=)` also takes a function of time
- The storm and the night need more exposure than you think (2.4 to 2.8). Check at phone size
- Two stills at once is fine, a still while a render runs slows both
- Watch 4 frames in a row for flicker before the full render: `still 3.00,3.03,3.07,3.10`
- Rendered frames are about 1 MB each, delete them when the short is done

Everything here is made by code. The only thing not made here is the MuseScore General sound font (MIT) that plays the music, and the Inter font (OFL).
