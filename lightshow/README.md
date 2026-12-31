# How many drones does one dead drone take down?

One short in five versions (same story, different first 2.7 seconds), drawn with the [round 21 kit](../round21_kit). 45 drones hold a pyramid like in a light show, the top one gets switched off, and the only thing that changes is the gap between them.

Every flight is 45 stock ArduCopters (4.7.3) running in SITL, in one physics world where they can hit each other. The numbers on screen come from the logs.

| Gap sideways | Gap between rows | On the ground (counting the one switched off) |
|---|---|---|
| 2.2 m | 1.6 m | 5 of 45 |
| 1.15 m | 1.2 m | 11 of 45 |
| 0.95 m | 1.2 m | 36 of 45 |

So the last 20 cm is what makes the difference. With a big gap the dead drone falls through the hole in the rows below. With a small one there is no hole, every hit makes another falling drone, and those need a hole too.

It's one flight for each gap, so another run would give slightly different numbers. Any propeller blade that touches something breaks off here, real life is a bit kinder.

The real show in the video is Melbourne, July 2023: 427 of 500 drones lost. The wind went over the limit, some drones dropped into others and collided. [Accident report](https://www.atsb.gov.au/node/12449).

## What's in here

- The flights are the ones from round 22: [fly_domino.py](../round22/flights/fly_domino.py), and the logs `domino_far.json`, `domino_mid.json` and `domino_close.json` in [round22/data](../round22/data)
- `shorts/lightshow.py` the drones, the harbour, the counters. `shorts/lightshow_shots.py` the shots and captions
- `shorts/lightshow_song.py` the song and the sounds, one version for each opening
- `shorts/versions.py` cuts the five versions. `shorts/cover.py` makes the covers

Two things are changed for the picture only: drones lying on their back rest on the pier instead of a few cm inside it, and a drone that ended up balancing on two arm tips falls onto its legs.

## Run it

```
cp -r ../round21_kit ~/kl && cp shorts/*.py ~/kl && export LS_DATA=$PWD/../round22/data SOUND_KIT=$PWD/../grapes/sound && cd ~/kl
bash setup.sh && . ./env.sh
$PY lightshow.py still 1.2,14.5
$PY lightshow.py make --keep
$PY versions.py ABCDE
LS_V=A $PY $SOUND_KIT/kit.py make lightshow_song.py out/lightshow/vA out/lightshow/vA/silent.mp4   # then B to E
```

896 frames in 1080x1920, about 26 seconds each on 4 CPU cores.
