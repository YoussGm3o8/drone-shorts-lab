# Round 24: ArduMorph designs and dev conference topics

Five shorts drawn with the [round 21 kit](../round21_kit): a plane dropped from 35 km that has to land on a dot, a drone sawn in half in flight, how many drones it takes to lift a car, which drone drops the cake, and how far you can bend a drone's arm.

Every flight is a real ArduPilot 4.7.3 SITL run, and the numbers on screen come from its log. What's drawn or staged around it is listed further down.

| # | Short | ArduPilot feature and credit | Short script | Flight |
|---|---|---|---|---|
| 1 | I dropped a plane from 35 km | ArduPlane gliding with no motor, airbrakes, autoland. Inspired by [Vlad Artyshchuk's talk on the Canadian Space Agency's balloon program](https://www.youtube.com/watch?v=zc1h-QX8DbM) (DevCon 2026) | `shorts/space.py` | `flights/space.py` |
| 2 | How small can you cut a drone? | ArduCopter's Lua motor mixer, a tune per shape by [ArduMorph](https://github.com/YoussGm3o8/ArduMorph) | `shorts/cut.py` | `flights/cut.py` |
| 3 | How many drones lift a car? | up to 16 ArduCopter octocopters on ropes, one autopilot each. Inspired by [Leonard Hall's Cooperative Lift talk](https://www.youtube.com/watch?v=z7vKHRrLDbs) (2025) | `shorts/car.py` | `flights/car.py` |
| 4 | Which drone drops the cake? | six motors tilted sideways with a six way mixer, tunes by ArduMorph | `shorts/cake.py` | `flights/cake.py` |
| 5 | How far can you bend a drone? | ArduCopter with the settings of the straight drone, by ArduMorph | `shorts/bend.py` | `flights/bend.py`, `flights/bend0.py` |

## What's in here

- `flights/` starts SITL, flies and leaves a run in `runs/`. `am.py` flies ArduMorph specs, `lib/phys.py` and `lib/fleet.py` run my own physics next to one or many autopilots through SITL's JSON interface
- `data24/` the exported tracks, packed, so you can render without flying anything
- `shorts/` one file per short: scenes, vehicles, cameras, captions, music and sounds, all driven by the track. `r24.py` has what they share, `earthtex.py` paints the ground for the space one

## Run it

Set up a copy of the kit first, its README says how, then put this round in it:

```
cp -r ../round21_kit ~/k24 && cp shorts/*.py ~/k24 && cp -r data24 ~/k24 && cd ~/k24
gunzip data24/*.gz
bash setup.sh && . ./env.sh
export R21_OLD=1                      # how these were drawn. Without it: sharper and steady, but many times slower
$PY earthtex.py tex24                 # only for space.py
$PY cut.py still 0.4,6.2              # two pictures
$PY cut.py render && $PY cut.py finish
```

To fly them again you need ArduPilot 4.7.3 built for SITL and an ArduMorph clone. Set `ARDUPILOT_DIR` and `ARDUMORPH`, then `. ./env.sh`. Each script says at the top how to call it.

## Things I ran into

- **Starting at 35 km:** ArduPilot's position filter doesn't accept being more than 10 km below where it was switched on. So the plane really rides the balloon up from the ground first, sped up.
- **Thin air:** at 577 km/h and 33 km up the wing only feels as much air as at 56 km/h near the ground. Everything that depends on airspeed has to go by that number.
- **More than 12 motors:** ArduMorph stops there, because most flight controllers do. SITL goes up to 32, so `flights/cut.py` gets around that check for the 16 motor drone.
- **One smeared frame:** when a turn's quaternion flips sign between the two ends of the shutter, Blender blurs the thing through a full circle for that frame. `kit_fixes.patch` was the one line fix, it's in the kit now.
- **Sound:** the kit's whoosh was so loud that the limiter pushed everything else down. The same patch lowers it and lifts the quiet parts for phone speakers.
- **Bent arm:** settings made for the bent shape gave no better result than the ones for the straight drone, so the short doesn't claim they help.

## What's staged

- **Space:** the best of three flights, the other two stopped 31 and 48 m from the dot. My own 2 kg glider and air, with a wind I picked (38 m/s at most, like a jet stream). It isn't the Canadian Space Agency's glider, and 35 km isn't space. The duck, rings, light beam, land and clouds are drawn, Earth curves about 6 times too much, and long parts are sped up. In the wind shots the plane's attitude is simplified.
- **Cut:** the saw, sparks and bits are drawn. In the simulation the drone splits at that moment and each piece carries on with its own motors only.
- **Car:** a 1150 kg box on springs and tyres, ropes as stretchy lines. I switch the drones off at set times. The car body, straps, frame, slack rope on the ground and dust are drawn.
- **Cake:** the cake's weight and grip are my numbers. The two drones fly closer together than in the log. The splat, candles and shed are drawn.
- **Bend:** I bend the arm at set times, no real frame would hold. The snowman stands where the drone came down in the log. In another run it held on until 118 degrees.
- Slow motion where it helps in all five.

Simulation only. No real vehicle has flown any of this, or an ArduMorph tune.
