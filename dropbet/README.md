# Motors off: which drone lands first?

One short in five versions, drawn with the [round 21 kit](../round21_kit). Two identical 249 g drones, 100 m up. One hovers, one flies flat out at 77 km/h. Both lose their motors at the same moment.

**The hovering one landed first in 16 of 20 pairs. The middle gap is 0.195 s. With the air switched off it's a tie, 4.53 s each.**

Every fall starts from a real ArduCopter 4.7.3 SITL flight: climb to 100 m, hover or fly flat out with the height held, then motor emergency stop. Time runs from the motors losing power to the first touch. The air on the falling drone is my own model, ArduPilot has nothing like it.

| Drone | Hovering lands, s | Flat out lands, s | Fast one later by, s | How far it goes, m |
|---|---|---|---|---|
| 1 | 6.99 | 7.17 | +0.18 | 46 |
| 2 | 6.73 | 6.83 | +0.10 | 51 |
| 3 | 8.21 | 8.05 | -0.15 | 32 |
| 4 | 9.34 | 9.24 | -0.10 | 36 |
| 5 | 7.23 | 7.84 | +0.60 | 60 |
| 6 | 6.48 | 6.60 | +0.12 | 46 |
| 7 | 8.79 | 8.85 | +0.05 | 36 |
| 8 | 8.69 | 8.97 | +0.28 | 36 |
| 9 | 6.00 | 6.19 | +0.19 | 62 |
| 10 (the film) | 6.59 | 6.79 | +0.20 | 51 |
| 11 | 8.40 | 8.89 | +0.49 | 46 |
| 12 | 7.05 | 6.91 | -0.14 | 48 |
| 13 | 9.21 | 9.51 | +0.31 | 30 |
| 14 | 8.63 | 8.53 | -0.11 | 39 |
| 15 | 6.73 | 7.15 | +0.42 | 59 |
| 16 | 9.02 | 9.41 | +0.39 | 33 |
| 17 | 6.07 | 6.12 | +0.05 | 56 |
| 18 | 9.21 | 9.63 | +0.43 | 36 |
| 19 | 6.38 | 6.65 | +0.27 | 56 |
| 20 | 5.95 | 6.36 | +0.42 | 59 |
Going forward at the cut: 77 km/h (21.4 m/s), climb or sink 0. Both of a pair are the same drone with the same build, and each drone differs: where the weight sits, free or stuck propellers, lift, how hard it is to turn. All 40 falls count. The film shows drone 10 because its gap is next to the middle one.

## Why

School math says sideways speed doesn't change a fall. That's true with no air. Drag grows with speed squared and points back along the path, so as soon as the fast one starts to fall, part of its bigger drag points up. Between 0.5 and 1.5 s the upward push is bigger on the fast one in 14 to 18 of the 20 pairs (18 at 0.75 s, the moment the film shows). After 2 s it is higher up in 18 of 20.

It doesn't always win the day. A drone tumbles, and which side it turns to the air can cost or save more than 0.2 s. That's the 4 pairs where the fast one was first.

## Where the numbers come from

- **Drag at each angle:** a wind tunnel table of a 300 g quad, drag coefficient 0.576 belly down to 0.225 edge on, area 0.0241 m². Free spinning propellers add 75 to 110%. Both from the [CEAS Aeronautical Journal, 2023](https://doi.org/10.1007/s13272-023-00702-w).
- **Lift:** NASA wind tunnel tests (Russell and others, 2016) say bare multirotor frames make very little lift, so the drones get between none and half of what a flat plate would.
- **How a quad falls:** rctestflight dropped real ones from up to 4,142 ft. They fell belly down and bobbing, with the propellers turning backwards.

My part: splitting the drag over the body and the four propellers, so that a swing is slowed by the air at each spot, and the ranges for where the weight sits.

Two faults found on the way, both would have changed the answer: my older drone model slowed a swing by an amount sized for a 1.5 kg drone, and in the first test the stick was let go before the motors stopped, so the fast one was already braking. `flights/RULES.md` has the rules and was written before the 40 flights.

What it can't say: nobody seems to have done this drop with real drones, so nothing here is checked against one.

## What's in here

- `flights/fly_bet.py` starts SITL and flies one drop, `flights/lib/drop4.py` and `fall4.py` are the drone and its fall, `flights/sweep4.py` is the quick sum without ArduPilot. `flights/results.jsonl` has a line for every drop, `flights/tally.py` counts them, `flights/why.py` compares the push. They also need the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib)
- `data/` the two falls used in the video, and `pile.npz` from the [grapes](../grapes) short
- `shorts/dropbet.py` the shots, `shorts/wk.py` the salt flat, the smoke, the blackboard and the button, `shorts/fk.py` the drone, `shorts/gk.py` the bear, `shorts/words.py` the words, `shorts/views.py` where the camera is for the arrows, `shorts/soft.py` smoke that doesn't shimmer
- `shorts/song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/batch.py` draws, `shorts/versions.py` puts the five versions together, `shorts/cover.py` draws the covers

## Run it

```
cp -r ../round21_kit ~/dropbet && cp shorts/*.py ~/dropbet && cp -r data sound ~/dropbet && cd ~/dropbet
bash setup.sh && . ./env.sh
$PY -c "import cv2; [cv2.imwrite(f'tex/clouds_{a}s.png',cv2.GaussianBlur(cv2.imread(f'tex/clouds_{a}.png',-1),(0,0),s)) for a,s in (('fair',4),('high',13))]"
SP=5 $PY batch.py                             # can be stopped and started again
SOUND_KIT=$PWD/sound $PY versions.py ABCDE
```

About 8 hours on 4 CPU cores.

## What's staged

The salt flat, the bear, the smoke and the colours. The two really land about 46 m apart, the last shot puts them next to each other. The landing is in slow motion.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples, VSCO 2 Community Edition), the rest is made in code.

Simulation only. Don't try this with a real drone.
