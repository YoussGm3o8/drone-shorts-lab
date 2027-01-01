# Off and on again, mid-air

One short in five versions, drawn with the [round 21 kit](../round21_kit). A 249 g drone's motors are switched off 100 m up, then switched back on, later and later. There's a birthday cake under it.

Every drop is a real ArduCopter 4.7.3 SITL run on my own 249 g quad: climb to 100 m, motor emergency stop on a switch (RC7_OPTION 31), then the switch goes back with full throttle. Heights are above the top of the cake.

| Motors on at | Drops | What happened |
|---|---|---|
| 60, 50, 40 m | 5 | stopped 25, 15 to 18 and 5 to 6.6 m up |
| 36.5 and 35.5 m | 3 | stopped 3.4, 1.05 and 0.94 m up |
| 35 m | 8 | all saved, 0.13 to 2.06 m left |
| 34.4 m | 4 | all saved, 0.09 to 1.81 m left |
| 34 m | 7 | 2 saved, 5 hit at 2.0 to 4.0 m/s |
| 33.5 and 33 m | 8 | all hit, 3.4 to 5.2 m/s |
| 32.5 m and lower | 5 | all hit, up to 19.5 m/s from 20 m |

The video uses 50 m, 40 m, the closest save at 35 m (13 cm) and the hardest hit at 33 m (5.2 m/s).

## Where the 34 m comes from

The drone falls at almost 20 m/s. After the switch it takes 1.07 to 1.17 s until the motors are at full power, and by then it has fallen 21 to 23 m. Stopping takes 11 to 13 m more.

What changes it, and the height it needs then:

| Change | Height |
|---|---|
| MOT_SPOOL_TIME .25 in place of .5 | 26 m |
| MOT_SPOOL_TIME 1.0 | 46 m |
| motors 20% stronger | 31 m |
| motors 20% weaker | 40 m |
| no push lost while sinking through its own wash | 32 m |
| 35% lost in place of 20% | 36 m |

## Where the numbers come from

- **Speed of the fall:** about 20 m/s with the propellers stopped, measured on seven multirotors in the [CEAS Aeronautical Journal, 2023](https://doi.org/10.1007/s13272-023-00702-w).
- **Push lost in its own wash:** up to 20%, from a NASA and Caltech study of descending rotors (Veismann and others, 15% calculated and 20% in the test).

What the simulator leaves out: a real drone can tumble while it falls, this one leans 20 degrees at most. The motors here listen the moment the switch goes back. Lots of real drones won't restart in the air at all.

## What's in here

- `flights/fly_restart.py` starts SITL and flies one drop. `flights/lib/drop.py` is the drone and its fall. `flights/results.jsonl` has a line for every drop, `flights/getdata.py` cuts the part the video needs out of a log. They also need the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib)
- `data/` the four drops used in the video, and `pile.npz` from the [grapes](../grapes) short
- `shorts/restart.py` the shots, `shorts/rk.py` the field, the cake, the cream and the mast, `shorts/fk.py` the drone and the switch, `shorts/gk.py` the bear, `shorts/restartwords.py` the words
- `shorts/restart_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/batch.py` draws, `shorts/versions.py` puts the five versions together, `shorts/restartcover.py` draws the covers

## Run it

```
cp -r ../round21_kit ~/restart && cp shorts/*.py ~/restart && cp -r data sound ~/restart && cd ~/restart
bash setup.sh && . ./env.sh
$PY -c "import cv2; cv2.imwrite('tex/clouds_fairs.png',cv2.GaussianBlur(cv2.imread('tex/clouds_fair.png',-1),(0,0),4))"
$PY batch.py oA oB oC oD oE fifty forty up close splat wake loop   # can be stopped and started again
HEDGE=.497 $PY batch.py brake                 # this shot with thinner hedges, a wide one looked like a spike
SOUND_KIT=$PWD/sound $PY versions.py ABCDE
```

About 8 hours on 4 CPU cores.

## What's staged

The cake, the bear, the field and the mast. The falls are moved sideways and turned so they all come down over the cake, and some shots show the same drop from another angle. The stop above the cake is in slow motion. The cream is made for the film.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only. Don't try this with a real drone.
