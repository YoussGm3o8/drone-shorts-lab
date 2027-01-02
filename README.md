# drone-shorts-lab

The experimental code behind my drone YouTube Shorts: small simulation setups that aren't part of [NOMAD](https://github.com/McGill-Aerial-Design/NOMAD) or [ArduMorph](https://github.com/YoussGm3o8/ArduMorph).

Everything here is real ArduPilot SITL flying. Rounds 6 to 8 are drawn in Gazebo Harmonic, rounds 9 to 12 draw the logged flights with three.js. The flying is never animated by hand, and every number in a video is computed from the run's own logs. Round 10 adds staged scenery and characters around the flights, listed in its README.

| Folder | Shorts |
|---|---|
| [round6](round6) | Landing on a moving truck, fake GPS into a tree, head on with ADS-B avoidance, swinging load, THROW mode |
| [round7](round7) | Goose strike, tug of war, payload drop, overloaded drone, barometer drift, backwards compass, lean race, hill, roof landing, power line |
| [round8](round8) | ArduPilot DevCon 2026 projects: freestyle Lua flips, Ice-Dart iceberg landing, car landing, two-drone beam lift, VTOL ship landing, 25-drone swarm, drone mesh, side thrusters, airshow, L1 PR |
| [round9](round9) | Autorotation, ZigZag sprayer, maze planners, sailboat, blimp, balance bot, tiltrotor, ROV sea floor tracking, thermal soaring, balloon drop from 18 km |
| [round10](round10) | Game shows: drone darts, power-up race, keepy-uppy, limbo, storm, upside down mower, SmartRTL candy forest, robot dog, blindfold flight, beep quiz |
| [round11](round11) | Flight test look: 45 degree wing, 32 motors, tail sitting biplane, tandem helicopter, Plane Follow, acro in a box, a plane designed by ArduMorph, coffee delivery, circle to flower, 100-drone light show |
| [round12](round12) | Mars gravity, 4 to 1 motors, engine out over the sea, landing on a flying plane, antenna tracker, tethered drone, flying backwards, AutoTune, 1 km race, snow search |
| [round13](round13) | Plane shorts: barrel rolls with a full glass of juice, a wasp in the airspeed tube, deepstall landing in a pool, crosswind landings, best glide speed with a dead engine |
| [round14](round14) | Multicopter stunts: a spinning windmill, flying like a frisbee, braking from 100 km/h, ten egg parachutes, herding sheep |
| [round15](round15) | Belly flop rocket, robot goalkeeper, self docking boat, helicopter with no tail rotor, underwater robot through seven holes |
| [round16](round16) | ArduMorph and dev conference topics: 100 drones with random motor layouts, a plane that switches its own engines off, a drone fooled by a train, a jump jet that bows, 3 planes against a mountain |
| [round17](round17) | Plane shorts: takeoff from a treadmill, sawing a wing off in flight, a paper plane that steers itself into a bin, a glider doing 510 km/h with no engine, a 2 m wing through a 90 cm door |
| [round18](round18) | Multicopters doing things they shouldn't: balancing a broom, the tablecloth trick, catching a falling egg, hovering in an elevator, playing Beethoven with the motors |
| [round19](round19) | Anything but a plain plane or quad: a helicopter falling at full power, a buggy jumping toy buses, a tractor backing up 5 trailers, a boat parked above a waterfall, a plane that parks on a wall |
| [round20](round20) | ArduMorph and dev conference topics: 26 letter drones, a sofa, piano and bathtub race, a folding drone, a jet boat with hydrofoils, 12 boats doing synchronized swimming |
| [round21_kit](round21_kit) | The renderer for rounds 21 to 24: a path tracer (Blender Cycles run from python) with places, worn vehicles, dust, water and rain, sound and captions. Comes with one finished short: which wall stops a drone? |
| [round22](round22) | Multicopters: a battery with no strap, a race against a train in a tunnel, 100 tennis balls against one drone, 45 drones where the top one gets switched off |
| [round24](round24) | ArduMorph and dev conference topics: a plane dropped from 35 km, a drone sawn in half in flight, 16 drones lifting a car, a cake delivery, a drone with a bent arm |
| [grapes](grapes) | How many grapes can a drone lift? A 249 g quad with a bowl on top, 35 to 56 grapes, with and without wind |
| [car](car) | Can a drone hover in a moving car? The same 249 g quad at a steady 50 km/h with GPS off and on, and what happens when the car brakes or pulls away |
| [chip](chip) | A chipped propeller turns the video to jelly: 4 mm and 10 mm cut off one tip of the same 249 g quad, how hard it pulls, and what the camera sees |
| [lightshow](lightshow) | How many drones does one dead drone take down? 45 drones in a pyramid like in a light show, the top one switched off, flown with three different gaps |
| [flipprop](flipprop) | One propeller mounted upside down on a 249 g quad: it still pushes up, just 44% as hard. It flies, turns right, and drops when it turns left |
| [lean](lean) | How far must a drone lean to beat a train? The same drone and the same 30 m head start at 10 to 90 degrees, and why tipping all the way doesn't work |
| [battery](battery) | Double the battery, does a drone fly twice as long? The same 248 g quad hovering with 1 to 5 batteries until it comes down |
| [restart](restart) | A drone's motors are switched off 100 m up and back on, later and later: how late can it still save itself? ArduCopter's own spool up decides most of it |
| [grab](grab) | A bear grabs a hovering drone and tips it: why does it fight back harder and harder? 1.8 times harder after 2 seconds at the same angle, then almost 2 m the other way when it lets go |
| [evolve](evolve) | 100 random drones, keep the best 10, copy them with small mistakes, 30 times over: what comes out, and why it still loses to a normal quad |
| [downwash](downwash) | What happens when a drone flies right over another drone? The same little drone under one its own size, then 6, 25 and 370 times heavier, with the air from the top one added to the simulator |
| [boat](boat) | Where does a drone land if its home is a moving boat? One that follows a boat at 25 km/h until the battery gets low, and three ways to move its home along |
| [fourbricks](fourbricks) | Same drone, same 2.3 kg brick, four spots: under it, on top, on a rope, strapped to one arm. 24 flights, only the brick on the arm brings it down, 6 out of 6 |
| [soft](soft) | A drone with 0 to 100% soft arms: the same quad with arms from carbon tube to pool noodle. 33% and 67% still fly, at 100% the arms fold up and the motors push sideways into each other |
| [jetblast](jetblast) | How close can a drone get to a jumbo jet? The same little drone tries to hold its spot behind a jet at take off power, 100 flights at each distance: 100 live at 300 m, 51 at 175 m, 1 at 50 m |
| [dropbet](dropbet) | Motors off: which drone lands first? One hovering, one flying flat out at 77 km/h, both from 100 m. 20 drones dropped twice each, the hovering one lands first in 16 of 20, with no air it's a tie |

Each round has its own README with setup steps, and each scenario folder explains what the script does and what it showed.

Simulation only. None of this has been flown on a real aircraft.
