# A drone with 0 to 100% soft arms

One short in five versions, drawn with the [round 21 kit](../round21_kit). Same drone, same motors, same controller settings. Only the four arms get softer, from a carbon tube to a pool noodle.

Arms don't only hold the motors, they keep them pointing up. Bend them enough and the motors push sideways into each other, not up.

ArduCopter 4.7.3 SITL on my own 1.5 kg quad, motors 30 cm from the middle:

| Round | Arm stiffness EI | What happens | Push that goes up |
|---|---|---|---|
| 0%, carbon tube | 93 N m² | flies, arms bend 1 degree at most | 100% |
| 33% | 0.45 | flies, arms bend about 14 degrees, rocks 7 degrees each way about 12 times a second | 96% |
| 67% | 0.224 | flies, arms flap by themselves about 9 times a second, up to about 100 degrees | 71 to 73% |
| 100%, pool noodle | 0.15 | never flies, folds up at full power, hops .19 to .80 m, on its back in 4 of 5 runs | 3 to 57% |

Percent is how far the arm bends under the same push, compared with a pool noodle. That was written down before the first flight, see [flights/RULES.md](flights/RULES.md). More in [flights](flights).

## Mine, not ArduPilot's

The bending arms: the last 25 cm of each one is five stiff pieces with springs between them (up and down, sideways, twist) in MuJoCo. Noodle numbers come from a polyethylene foam data sheet, its damping is a guess. Propellers don't break or hit each other in this simulator. Real ones would.

Real soft drones, and the same limit: [arXiv 2511.05426](https://arxiv.org/abs/2511.05426), [arXiv 2604.00496](https://arxiv.org/abs/2604.00496).

## What's in here

- `flights/fly_soft.py` starts SITL and flies one round, `flights/lib/soft.py` is the drone with bending arms. `flights/results.jsonl` has the scored runs
- `data/` the flights used in the video, 200 rows a second
- `shorts/soft.py` the shots, `shorts/fair.py` the funfair and the drones, `shorts/face.py` the small picture of the bear, `shorts/bk.py` the bear, `shorts/softwords.py` the words
- `shorts/soft_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/versions.py` puts the five versions together, `shorts/softcover.py` draws the covers

## Run it

```
bash shorts/setup_soft.sh ~/soft && cd ~/soft && . ./env.sh
$PY face.py make            # the bear's face, it goes into the other pictures
SPP=4 $PY soft.py make      # the shots, WORKERS=2 is faster with enough memory
$PY versions.py ABCDE       # the five films with their sound
$PY softcover.py B 17.6      # a cover
```

The song needs fluidsynth and the FluidR3 GM soundfont (apt: fluidsynth fluid-soundfont-gm). About 4 hours on 4 CPU cores.

## What's staged

The bear, the funfair, the tube man, the wobble at the start of version E, and the end where the arms get stiff again. The end of the 33% and 67% rounds runs at a quarter of the speed and says so, the close look at the folded drone at about a third. The propellers are drawn turning slower than real ones.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples) and FluidR3 GM (MIT), the rest is made in code.
