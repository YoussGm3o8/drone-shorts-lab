# How these shorts are made

This is the playbook behind the drone shorts in this repo: where every asset, sound and frame comes from, how the flights are run, and what I learned from feedback. It's meant as a starting point for the next batch. Round 8 (`round8/`) is the most complete example, so the file paths below point there. Round 9 (`round9/`) keeps the flights and the music and UI ideas but draws the logs with three.js in headless Chromium instead of Gazebo: faster, no GPU or X display, a softer toy-world look. Its setup and gotchas are in `round9/README.md`.

Everything in the videos is made from code. There's no stock footage, no stock music, no 3D models downloaded from the web, and no AI video generation. That keeps every frame honest (the drone really flew that path in ArduPilot SITL) and every asset free to publish.

## 1. The pipeline at a glance

```
research the project  ->  fly it in SITL (+ Gazebo)  ->  log poses and MAVLink
        ->  replay the log in a render-only Gazebo world (one camera per shot)
        ->  paint the sky, haze, grade  ->  draw 2D explainers and captions on top
        ->  compose the music to the cut, add a few synced sound effects  ->  mp4
```

One short = one script in `round8/shorts/sNN_name.py`. One flight = one function in `round8/fly.py` (or `round8/ship/fly_ship.py` for ArduPlane).

## 2. Picking and researching a topic

The shorts that land best explain one real ArduPilot project, show it working, and credit the people behind it.

Where I found topics:
- **ArduPilot DevCon program** (2026 was at Carleton, Ottawa): carleton.ca/utili/ardupilotdevcon2026. The talk titles and speakers are there, abstracts usually aren't.
- **The talk's own material**: slides (Andy Piper publishes his at andyp1per.github.io/presentations), the team's blog (Marine Drone Tech posts their ship landing changes), and papers (the DART car landing is in J. Field Robotics, DOI 10.1002/rob.70069).
- **News write-ups** for hardware projects (the Ice-Dart iceberg gear was covered by suasnews and IEEE Spectrum).
- **ArduPilot's own source**, which is the best source of all for anything software. For the ship landing short I read `libraries/AP_Scripting/applets/plane_ship_landing.lua`, `libraries/SITL/SIM_Ship.cpp` and the `ShipLanding` test in `Tools/autotest/arduplane.py`, then used the real numbers (holdoff distance formula, throttle stage thresholds, beacon sysid 17 at 5 Hz) in the explainers.

Rules I follow:
- Credit by name, team and talk title on screen and in the description.
- When something is my own model or an approximation (my sim leg physics, a push force standing in for reversed motors), say so in the description. Never present my recreation as the team's code.
- Ask the person who knows. The Ice-Dart gear was first animated wrong (friction on the spines). The real mechanism is a servo squeezing a stack of metal washers to set the friction for the drone's weight, so it can land at 4 to 6 m/s without bouncing. Check the mechanism before animating it.

## 3. Flying it for real

Every flight is ArduPilot SITL. The scripts only send what a ground station or companion computer would.

- **Copter shorts**: ArduCopter SITL + Gazebo Harmonic over the JSON interface (ardupilot_gazebo), in lockstep. `lib/sim.py` writes the world SDF, starts `gz sim` and SITL, and records every link pose to `runs/<name>/poses.csv`. `lib/mav.py` is a small pymavlink wrapper and logs MAVLink to `mav_*.jsonl`.
- **Plane / VTOL shorts**: ArduPlane SITL with its built-in physics (`--model quadplane`), no Gazebo needed for the flight. `ship/fly_ship.py` logs everything to `log.jsonl` and the render reads it with `lib/shipdata.py`.
- **Run the real thing when it exists.** Short 1 v2 flies its flips with ArduPilot's own `Flip_Mode.lua`. Short 5 lands on the ship with ArduPilot's own `plane_ship_landing.lua` applet, set up exactly like the autotest. A script I wrote myself is only for when the team's code isn't public (Andy's AutoAcro), and then I build it the way the talk describes.
- **Use ArduPilot's own fault and world tools** where they exist: `SIM_SHIP_*`, `SIM_BARO_DRIFT`, `SIM_MAG1_ORIENT`, FOLLOW mode fed a GLOBAL_POSITION_INT, RC override for pilot input.
- **Real physics in Gazebo** for anything mechanical: ropes (ball-jointed links), detachable joints for grabbing, joint friction and springs for landing legs, kinematic cars, pushes via ApplyLinkWrench.
- **Build the author's branch when the code is public.** Short 7 builds Kwaku Richter's AP_SwarmMesh fork for SITL (`./waf configure --board sitl --no-submodule-update`, then `./waf copter`) and runs his own follower script on 12 copters. Sniffing the SITL multicast group (`swarmnet/sniff_mesh.py`) gives the real packets for the explainer, byte for byte.
- Keep the failed setups as comparisons. My first short 7 run had every drone streaming, the SITL mesh flooded (195 packets/s against about 100/s each drone drains) and the followers froze. His own scale test already turns follower streams off for that reason, so that run became the "first try" shot.
- **Add the hardware SITL doesn't have.** Short 8's drone has four side thrusters. SITL's frame code takes a per-motor position and thrust direction from the frame JSON (`motorN_position`, `motorN_vector`), but the motor count comes from the frame template, so `thrusters/octa_quad_lat.patch` adds a 12-motor `octa-quad-lat` template (8 lift motors plus 4 with zero roll/pitch/yaw factors). The Lua script drives the extra four with `SRV_Channels:set_output_pwm` on Script outputs.
- **Compare fairly.** When one controller is "better", give the baseline its own best gains. In short 8 the split controller wins because it can run 4 to 5 times the gain without rocking; with equal gains the two were the same. I swept the gains for both, kept the best calm tilt-only gain, and showed the too-high gain as its own shot.
- **Script the weather.** A seeded gust table written into `SIM_WIND_SPD` every 20 ms by the same Lua script gives every run the exact same air.
- Write the event times (status texts, mode changes, touchdowns) to `events.json` so the video script can cut on them instead of on hand-typed timestamps.

## 4. The airframes (ArduMorph)

The drones are [ArduMorph](https://github.com/YoussGm3o8/ardumorph) airframes (branch `build-fixes`):

```
python -m ardumorph.cli gazebo-export examples/<kind>.toml <out>     # Gazebo model
python -m ardumorph.cli predict examples/<kind>.toml -o <out>         # predicted tune
```

`lib/am.py` copies an exported model into `models/`, sets its SITL port and starts SITL with the frame setup, the predicted tune and ArduMorph's onboard Lua adapter. So the flight physics are ArduMorph's.

ArduMorph's own Gazebo visuals are grey boxes, so the render world swaps them for detailed meshes built in code from the same rotor layout:
- `lib/looks.py`: carbon plates (shapely outlines extruded with trimesh), motor bells, battery, canopy, LEDs, props. A spinning prop is a translucent blur disc, a stopped one is the sharp blade mesh. `blade_yaw` lets a slow-mo shot show the blades actually turning, even backwards.
- `lib/qplane.py`: the quadplane for short 5, lofted from the ArduMorph `quadplane.toml` numbers (2 m wing, booms at the lift prop positions, tractor cruise prop).
- `lib/icegear.py`: the Ice-Dart leg (pivots, washer stack, servo lever, torsion spring, spines).

**Check the looks before the full render.** `python lib/preview.py <kind> <style>` renders stills of an airframe, and `PREVIEW=86,260,467 python shorts/sNN.py check 86 260 467` renders just those frames into a contact sheet at `/tmp/contact.jpg`. Look at it every time you touch a model or a camera.

## 5. Scenery and textures

All in code, nothing downloaded:
- Textures (grass, asphalt, ice, rock, deck, facades) are fractal noise images made with numpy + Pillow: `assets/gen/gentex.py`, `assets/gen/mow.py`, `scenery.make_tex`, and the deck function in `shorts/s05_ship.py`.
- **Open water is painted per pixel, not textured.** A tiled ocean texture repeats and grey wake meshes look like stripes. In the ship short the sea is a magenta emissive plane that gets keyed like the sky, and `lib/seapaint.py` paints every sea pixel from its own ray: five drifting noise octaves for the waves (each faded out when it gets smaller than a pixel, so far water doesn't alias), normals, a Fresnel reflection of the painted sky, a sun glint, crest colour and a few whitecaps. Pass it to `sh.base(i, ground_z=SEA, ground_fn=...)`. Foam is a function of the sea point too: the wake in `s05_ship.py` measures how far each point is behind the ship along its real logged track (a circle fitted to the SIM_SHIP positions) and how far off it, so the wake, the Kelvin arms and the prop wash curve with the turn.
- Meshes (ground, trees, hills, houses, birds, the tuna boat, the iceberg) are built with numpy/trimesh: `assets/gen/genmesh.py`, `assets/gen/birdmesh.py`, `lib/scenery.py`.
- Mountains far away need a far clip plane. `render.CLIP` defaults to 0.05..900 m; short 9 sets `R.CLIP = (0.2, 9000)` so the alps 4 km out show. `scenery.alpine()` builds a lake basin with ridges from a polar grid (721 angles x 100 radii, coarser rings would look spiky) and returns the height function too, so `forest_on()` can stand pines on the slopes and the snow texture follows height.
- `scenery.desert()` (short 10) builds a sand floor with flat-topped mesas from a polar grid: wobbly cliff edges, a talus apron, an optional upper tier, banded sandstone from `_mesa_grad` (keep the palette close in tone and add dark vertical streaks, or it reads as a layer cake), and `shrubs()` scatters squashed blob clumps. Keep the sand ground plane inside the flat area (1100 m here) so it doesn't z-fight the desert floor.
- Each short gets its own setting and light: a farm field at noon, an Arctic iceberg, a drag strip, a container yard, open sea. `look.STYLES` holds the sky and light presets (day, morning, sunset, storm, ocean...).

## 6. Rendering the frames

`lib/kit.py` is the shot builder:
- A `Short` is a list of `Shot`s. A shot is a slice of flight time (`segs=[(t0, t1, speed)]`, speed < 1 is slow motion) and a camera function (chase, orbit, fixed, rail, a camera in the ship's frame...).
- All shots go through **one** Gazebo ogre2 render pass: the flight's poses are written to a replay file, and a tiny system plugin (`plugin/src/Director.cc`) plays them back while a 1080x1920 camera saves frames. Renders are cached by a hash of the cameras and poses.
- The world has a magenta background. `lib/look.py` keys it out and paints a sky per camera (gradient, sun glow, clouds), hazes the ground by distance, then adds bloom, a grade, vignette and grain. A second mask pass of just the drone keeps the haze off it.
- A plane is small and fast. At `hfov=0.5` a camera flying beside it with a smoothed offset (`side()` in `s09_aero.py`) keeps it big all the way through a loop; a chase camera looks at the wrong spot on vertical lines.
- Smoke trails (short 9): draw the trail as a coverage map, not as stacked strokes. Every old pose gets a round-capped segment whose width grows and whose alpha fades with age, all drawn with cairo `OPERATOR_LIGHTEN` into one grey map, blurred in two passes, then laid over the frame as white. Plain alpha strokes overlap into beads. Fade by depth, not by pixel width, and start the trail at age 0 or it begins hundreds of pixels behind the plane. Put the plane back on top from its mask so it stays in front of its own smoke.
- 2D overlays are drawn with cairo on top: trails, arrows, labels that track 3D points (`sh.proj`), panels and captions (Inter font).
- The explainers are separate 2D animations driven by the flight log, not made-up curves: `lib/icepanels.py`, `lib/carpanels.py`, `lib/liftpanels.py`, and the ship panels. Whenever an on-screen number exists, it's read from the log.

## 7. Music

Every short gets its own composed track in its own genre, matched to the topic and the cut. `lib/music.py`:
- Parts are General MIDI programs written note by note with mido, rendered with **FluidSynth** and the free **FluidR3_GM** soundfont (`apt install fluidsynth fluid-soundfont-gm`).
- A few layers are synthesized in numpy on top: sub bass, riser, impact, reverse swell. Then a master bus (drive + limiter).
- `Song.fit(drop_t, bars_before)` sets the tempo so the key moment lands exactly on a downbeat.
- Round 8 genres: synthwave (flips, 110 bpm E minor), orchestral with celesta and pizzicato (iceberg, 100 bpm D minor), liquid drum and bass (car at 110 km/h, 174 bpm F minor), funk with clav, slap bass and brass (beam lift, 104 bpm E minor), sea shanty (ship landing, 104 bpm D minor), deep house (swarm return home, 122 bpm A minor), chiptune electro (drone mesh, 140 bpm C minor: GM pads and drums plus numpy pulse-wave arps, lead and triangle bass, see `voice()` in `shorts/s07_mesh.py`), surf rock for the airshow (168 bpm E minor, tremolo-picked clean guitar lead, offbeat rhythm stabs, combo organ, picked bass, a tom fill and crash on each cut, stop-time under the whole-show shot, see `shorts/s09_music.py`), Québécois reel (power-line drone in Sherbrooke, 116 bpm D major: an original reel written out as note names, two reel bars per 4/4 bar so it runs in sixteenths, GM fiddle, accordion, guitar boom-chuck, bass, podorythmie feet as kick heel plus wood-block toe, spoons on tambourine, see `shorts/s08_music.py`).
- Short 10 is a flamenco rumba (126 bpm, Am G F E ending on E major): nylon guitar rumba strum with the muted golpe on 2 and 4 and a rasgueado roll into every cut, a second nylon guitar for the melody, acoustic bass tumbao, palmas, cajón (kick and rim) and shaker. See `shorts/s10_music.py`.
- Short 9's only effect is the prop: a blade-pass buzz whose pitch follows logged throttle and airspeed and whose level follows the camera distance, silent in the wide shot.
- Two of short 8's sounds follow the log instead of the beat: a wind bed whose level follows the same gust table the drones fly in, and a duct-fan whir whose pitch and level follow the logged side-thruster force while that drone is on screen.

Pick the genre from the scene's feeling first. Arrange it per shot: quiet intro, drop on the hook, break under the explainer, a lift for the payoff.

## 8. Sound effects

The rule from feedback: **few sounds, each one tied to something you can see.** Too many effects that don't match the picture made earlier rounds feel cheap.

In round 8 every effect is synthesized in `lib/comp.py`, so nothing needs a license:
- `motor_audio(dur, rpm_fn)`: rotor hum whose pitch follows the logged throttle, so it rises on a punch-out and drops on a cut.
- `thud`: a touchdown, placed on the exact frame of contact.
- `whoosh`, `blip` (and `snap`, `zap` in `lib/fx.py`): only on a visible event (a fast pass, a label popping in, a latch closing).

Round 7 also used WAVs from a sound effect library. Those can't be redistributed, so `assets/sfx/` is git-ignored. Drop your own WAVs with the same names in there if you want them.

## 9. Mix, encode, publish

- `sh.finish(mix, path)` writes the WAV and encodes H.264 with ffmpeg at 30 fps, 1080x1920.
- Description: what the project is, who made it (names, team, talk), what in the video is real SITL and what is my approximation, and a link to this repo. YouTube descriptions can't contain angle brackets.

## 10. Lessons from feedback (round 8)

- Generic Gazebo flights are bland. Explaining **how** the project works with 3D models and 2D animations is what makes a short worth watching.
- Run the actual Lua script or applet with real physics, not a lookalike.
- Model the real mechanism (the washer stack, the reversed motors, the legs folding flat) and show it doing its job.
- Each short needs its own music style and its own scenery.
- Few sound effects, always synced to the picture.
- The drone has to look good: check contact sheets before every full render.
- Small drones vanish against trees and hills. Put the camera below the formation and look up so they sit against the sky, and keep it within about 10 m of the drone you're talking about.

## 11. Gotchas

- If every render suddenly segfaults in `Ogre2RenderEngine::CreateRenderSystem`, the Xvfb display died. Start `Xvfb :99 -screen 0 1920x1080x24 +extension GLX` again.
- Pass a custom ground with `Short(..., ground_xml=S.ground(...))`. Adding a second model named `ground` to the scene makes Gazebo refuse the world.
- `ApplyLinkWrench` and `gz topic` from the CLI land about 0.4 s late. Send the command early.
- A DetachableJoint to a static model silently turns off collisions. Joint to a heavy, collision-free, non-static anchor model instead.
- The EKF lags too much for a contact-timed trigger. Read the true pose from Gazebo over UDP (the Director plugin streams it).
- In `lib/mav.py`, check the type masks when you send yaw. A wrong bit silently ignores yaw.
- Gazebo refuses colour values above 1.0 in a material and then renders nothing. If a render returns zero frames, read `renders/<name>/gz.log`.
- Recent scipy wants single-axis `Rotation.from_euler('z', a)` angles shaped `(N, 1)`.
- ArduPilot 4.7 renamed the WPNAV speed params to `WP_SPD`, `WP_SPD_UP`, `WP_SPD_DN`, `WP_ACC`, in m/s.
- If the Gazebo apt server is unreachable, build Gazebo Harmonic from source with vcstool (see `tutorial/`).
- Saved camera frames can land one replay step off the pose you asked for. `kit._preview` repeats each pose three times and keeps the middle frame; in the full render, check a frame at each cut.
- Renders are cached by a hash of the world, the cameras and the poses. That hash now also covers the mesh files the world points to; before that, a changed mesh at the same path quietly reused the old frames.
- Gazebo culls back faces. A cap or panel wound the wrong way is invisible from the side you look at (short 5's transom made the stern see-through). Check the face normals point outward, and give a flat cap its own vertices so it isn't smooth-shaded into the sides.
- A rounded box with a stroke keeps its outline visible at zero alpha unless the stroke alpha follows the fill (fixed in `Vec.rrect`). Skip drawing anything whose fade is 0.
- SITL's `--model frame:file.json` wants the JSON path relative to SITL's working folder. An absolute path panics with "failed to load". Frame names match by prefix, so a new template must come before any longer name that starts the same way.
- `SIM_WIND_DIR` is where the wind comes from: 90 pushes the drone west. The wind starts after a 5 s delay and is low-passed by `SIM_WIND_TC`.
- `plane_aerobatics.lua` starts a schedule from an RC switch. With RC override the switch channel also sets the flight mode, so put the mode switch on a channel you hold still (ch8 is the default `FLTMODE_CH`: hold it in slot 5 or 6 with `FLTMODE5 13` TAKEOFF, `FLTMODE6 7` CRUISE) and start tricks with `RC7_OPTION 300` / `RC9_OPTION 301` on other channels. After setting `TRIK_ENABLE 1`, restart SITL (no wipe) before the `TRIK_*` params exist.
- Testing a PR: make a `git worktree` of your ArduPilot checkout, cherry-pick the PR's commits, init the submodules and build. Point the flight script at it with its own env var: the env script sets `ARDUPILOT_DIR` to the stock build, and a script that reads `ARDUPILOT_DIR` silently flies the wrong binary. Short 10's PR logs its own `RLAG` message (K, demanded, modelled and measured lateral acceleration), which is where every number on screen comes from. `CMD` log messages carry the upload time, not when an item starts: use the `MSG` lines ("Mission: N ...") to cut the log into mission legs.
- `./waf` fails with "install empy" outside the venv that has empy 3.3.4. Source the env script first.

## 12. Setup

Gazebo Harmonic, ArduPilot built for SITL (`./waf copter` and `./waf plane`, set `ARDUPILOT_DIR`), ardupilot_gazebo built (`ARDUPILOT_GAZEBO_DIR`), the Director plugin built (`cd round8/plugin && mkdir build && cd build && cmake .. && make`), and Python 3 with:

```
pymavlink numpy scipy lxml trimesh shapely pillow pycairo mido
```

plus `ffmpeg`, `fluidsynth` + `fluid-soundfont-gm`, the Inter font, and an X display (`Xvfb :99`) because this OGRE build renders through GLX. ArduMorph exports go in `AM_OUT`. Then see `round8/README.md` and `round8/run_all.sh`.
