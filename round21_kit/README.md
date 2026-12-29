# Round 21 kit

A path tracer (Blender's Cycles, run from python, no GPU) in place of the three.js engine, plus captions, colour and sound.

- `r21/` the code. `world.py` sky and ground, `places.py` ready places, `craft.py` a worn quad, `old.py` vehicles from older rounds, `fx.py` dust, debris, rain, spray, sparks, tyre marks, `film.py` the driver, `steady.py` clean and flicker free frames, `post.py` colour and captions, `sound.py` sound and music
- `example.py` two shots that use most of it. Copy it to start a short
- `models/` vehicles saved from the older rounds: plane, vtol, theli (tandem heli), heli, jumpjet, car, buggy, tractor, workboat, hydro (foil boat), rov, penguin, freight. `old.load('models/plane.json')` finds the packed `.gz` by itself. Only car, plane and workboat are in the repo, make the others with `tools/getmodel.mjs`
- `tools/getmodel.mjs` saves any other vehicle from an older round, `tools/export.py` turns a flight log into a track
- `looks.jpg` the places and vehicles

## Set up

```
cp -r round21_kit ~/k21 && cd ~/k21
bash setup.sh && . ./env.sh                                       # packages, Blender, textures
$PY example.py still 0.7,1.8                                      # two pictures in out/example/
```

Work on the local disk, copy back only finished files. ArduPilot and the flight helpers are the same as in rounds 12 to 20 (`round12_kit/setup/2_ardupilot.sh`, `round18/lib`, `round18/flights/fly_egg.py` is a good one to copy).

## From flight log to mp4

1. **Fly** in SITL as before, then `$PY tools/export.py <tag>` reads `runs/<tag>/flight.BIN` and writes `data/<tag>.json`: place, attitude and any log channel at 50 Hz.
2. **Write `<short>.py`** from `example.py`. `T=Track('data/x.json')` gives `T.pos(t)`, `T.quat(t)`, `T.vel(t)`, `T.get('m1',t)`, `T.mark('text')`. A `@F.scene('name')` function builds a place once. A `@F.shot(seconds,'name')` function gets the time inside the shot and moves things and the camera. It must work from the time alone, frames are not drawn in order.
3. **Look:** `$PY x.py still 1.2,4.5` (full look with captions, about 40 s each, one at a time), then `$PY x.py sheet 24` for the whole short on one page. Do both before a full render.
4. **Flicker check:** `$PY x.py flicker 3.2` on every kind of shot (a close one, grass, fur, leaves). It draws frames in a row, prints one number and leaves a picture `flicker_03.20.png`, the worst spot in 4 frames in a row. Up to .3 is steady, from .45 on the full render waits until it is fixed. Look at the picture too.
5. **Render:** `$PY x.py make` in the background. It draws shot after shot, puts each one in `out/x/parts/NN_shot.mkv` (near lossless) and deletes its raw frames. `make fly gust` does only those shots, `make --keep` keeps the frames. It skips what is there, so a stopped render carries on. To redo a shot, delete its part. Look at every part at full size, some frames in a row, before you finish.
6. **Sound:** `F.sound=fn`, see the end of `example.py`. `$PY x.py sound` makes only the wav, in seconds.
7. **Finish:** `$PY x.py finish` joins the parts, adds the sound and leaves `out/x/x.mp4` (1080x1920, 30 fps, about -13.5 LUFS). Sound changes without a new render: edit and run `finish` again. Captions, numbers, exposure and colour are in the parts, so for those keep the frames (`--keep`), delete the part and run `make` again, it only grades. `$PY x.py look 3.2` shows a finished frame.

**On GitHub's machines** (free for a public repo, no computer of your own needed): put the short in the repo as a folder with `shorts/<short>.py` next to its other scripts and its `data/`. Then, in the repo:

```
bash round21_kit/tools/draw.sh ask grapes grapes.py 14      # a number of slices (up to 15), or a list: fly56 580-599 3/14
git add draw.json && git commit -m "draw grapes" && git push  # this starts it, no other push does
bash round21_kit/tools/draw.sh get ~/k21/out/grapes/parts   # when the run is green: fetch and unlock
$PY grapes.py finish                                        # in ~/k21, then look at it
bash round21_kit/tools/draw.sh clean                        # after the join: delete the temporary branch and the key
```

`ask` makes a throwaway key and writes `draw.json`, with only the public half in it. Each machine draws one part and locks it with that key, so nobody else can watch it, and the last job puts all of them on a branch `draw-tmp-<run>`. The other half of the key stays in `~/.draw_key`: lose it and the parts have to be drawn again. A part that failed is missing from the branch, ask for just that one again. If the short needs anything made before drawing, put it in `<folder>/draw_setup.sh` (see `grapes/`).

Use it for final draws only. Stills, sheets and the flicker check are done before that on your own side. GitHub's machines are meant for work on the repo's own code, so no timer, one draw at a time, a few per short.

**Two machines of your own:** give each its own part (`make 1/2` here, `make 2/2` there, or shots, or frames like `make 567-596`), copy the parts into one `out/x/parts/` and run `finish` there. A part draws 4 frames more on each side for the averaging and leaves them out of its file, so you can split anywhere. Files with shots and files with frame ranges mix, as long as together they are the whole short.

Speed on 4 cores: 30 to 65 s a frame, close fur is the slowest. A 25 s short is 8 to 10 hours, half of that on two machines. Don't go smaller or lower to save time, that is what flickered. Keep the total short.

### Why it draws this way

The first version drew 576x1024 with 4 to 6 light samples a pixel, cleaned up each frame alone and enlarged it. The cleaner had too little to go on and painted new shapes in every frame, so fur, leaves and grass crawled. Now:

- 1080x1920, at least 8 samples (a lower `spp=` in a shot is raised to 8), each frame cleaned at full size
- a second pass of 3 s saves where every point moves, exactly, straight from the scene. Each frame is averaged with up to 4 on each side along that path, inside the same shot. A pixel only joins if the path leads back, the depth fits and the colour is close, so nothing smears. Things that move fast stay as drawn, they are motion blurred anyway
- light sharpening, no grain

`Film(steady=False)` or `R21_OLD=1` in front of a command gives the old look, to compare.

## Places

`places.airstrip(sun=(150,14),clouds='golden',wet=0)`, `desert()`, `snowfield()`, `street(night=True,wet=.6)`, `hall()`, `sea()`, storm is `airstrip(sun=(150,40),clouds='storm',wet=.6,sun_e=.4)` with `fx.Fall('rain')`. Build your own from `world.sky`, `world.plane`, `mats.ground(kind)` with asphalt, concrete, dirt, sand, snow, rock, plaster. Call `world.haze(900)` last, it fades far things into the sky and does most of the work for depth. At night or indoors give it a dark `color`.

`clouds`: golden, fair, high, storm. A low sun from the side, or behind the camera's shoulder, shows the subject best on a phone. Behind the subject is pretty, but a dark drone goes black. Put the camera low, near the ground, with something close to the lens.

## Vehicles

`craft.quad()` is new and stands up to close shots. It's dark, so on a phone it turns into a silhouette. `craft.shell(q,number='07')` right after it adds a bright orange cover and coloured arms, that's what the pilot (`pilot/walls.py`) uses. The rest come from the older engine and get real materials, chipped edges and dust on the way:

```
P=old.load('models/plane.json'); P.pose(pos,quat,[prop angles in rad]); P.move(ail=.2,ele=-.1,rud=0); P.part['spin0']
```

Another one from the repo (needs `npm i three puppeteer-core` and a Chrome, `NODE_MODULES` and `WII_CHROME` point to them):

```
node tools/getmodel.mjs <repo>/round20 craft2.js 'plane({a:"#2c6e8f",tag:"YG"})' models/plane2.json --probe 'ail:set(.3)' 'ele:set(0,.3)' 'rud:set(0,0,.3)'
```

For the bear cars (`buggy`, `heli`, `tractor`) run `tools/fitbear.py` after it, or the bear's ears and headset go through the buggy's roof and the helicopter's glass.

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
- Water: use `places.sea()` or `places.Water`. It is fixed in place and moves by time alone. Never slide it along with the boat or it twitches. Waves very close to the lens go soft, keep the camera a metre or more up
- Captions stay inside y 270 to 1430, and x up to 925 below y 900. `F.text` and `F.number` already do. Leave the middle of the picture to the subject
- A white or yellow thing in low sun burns out: lower the exposure, `F.shot(...,exposure=)` also takes a function of time
- The storm and the night need more exposure than you think (2.4 to 2.8). Check at phone size
- One still at a time, a still while a render runs slows both
- A still never shows flicker. Run `flicker` (step 4)
- Raw frames are about 20 MB each, so render on the local disk with 5 GB free. `make` cleans up after each shot.

Everything here is made by code. The only thing not made here is the MuseScore General sound font (MIT) that plays the music, and the Inter font (OFL).
