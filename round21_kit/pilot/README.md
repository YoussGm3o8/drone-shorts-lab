# Pilot short: which wall stops a drone?

The first finished short with this kit. One drone, 60 km/h, four walls: paper, glass, 81 empty cardboard boxes, bricks.

The drone is flown by stock ArduCopter 4.7.3 in SITL, in GUIDED mode. The crash is PyBullet, hooked into the same physics loop, so the autopilot feels every hit. The speeds on screen come from those runs.

| Wall | Speed before | Lowest speed after |
|---|---|---|
| Paper | 60 km/h | 60 km/h (the sheet has no weight here, the paper is worked out afterwards from the drone's path) |
| Glass, 4 mm toughened | 60 km/h | 48 km/h |
| Boxes, 420 g each | 60 km/h | 11 km/h |
| Bricks, 2.2 kg each, no mortar | 60 km/h | 0 |

## Files

- `flight/fly_walls.py` starts SITL, flies at the wall and saves the drone and every loose piece
- `flight/lib/smash.py` the walls: when the glass breaks, how the boxes and bricks move, when a propeller snaps
- `flight/lib/quadp.py`, `phys.py`, `sim.py`, `base18.py` the drone's physics and the SITL helpers from round 18
- `flight/paper.py` the sheet of paper, torn by the drone's path from the empty run
- `flight/ana.py` prints speed against time for each run
- `walls.py` the short: scene, shots, captions, sound

## Run it

Set up the kit first (`../setup.sh`), then the flights need ArduPilot 4.7.3 built for SITL and `pip install pybullet pymavlink`, same as [round 18](../../round18#run-it).

```
cd flight && mkdir -p runs
python fly_walls.py none 0 none
python fly_walls.py glass 1 glass
python fly_walls.py boxes 2 boxes
python fly_walls.py bricks 3 bricks
python paper.py none
cd .. && python walls.py sheet 24     # quick look
python walls.py render && python walls.py finish
```

Credit: ArduPilot developers. Simulation only.
