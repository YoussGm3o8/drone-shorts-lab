# Can a drone hover in a moving car?

One short, drawn with the [round 21 kit](../round21_kit). The car does a steady 50 km/h with the windows shut. The same drone hovers in it with GPS off, and hits the back window as soon as GPS is on.

Every flight is a real ArduCopter 4.7.3 SITL run on my own 249 g quad, inside a cabin 2.2 m long, 1.3 m wide and 1.15 m high. The air in the cabin moves with the car.

| Flight | What happens |
|---|---|
| 50 km/h, GPS off (ALT_HOLD), pilot nudging the sticks | hovers for 20 s, never more than 18 cm off the middle |
| Same, hands off the sticks | drifts, touches the side after about 4 s |
| Same, then the car brakes at 4 m/s² | hits the windscreen after 0.7 s at 7 km/h |
| 50 km/h, position hold with GPS (LOITER) | hits the back window in less than a second at 13 km/h |
| Parked, then pulls away at 2 m/s² | GPS on or off, back window after 1.3 to 1.4 s |
| Pulls away as gently as 0.3 m/s², GPS off | still touches a wall after 2.9 s |

## Why

At a steady speed the air in the car moves with the car, so for a drone that only holds its height and level it's like hovering in a parked one. With GPS it holds a spot on the road instead, and the car drives away from that spot at 50 km/h.

Braking and pulling away are different, there the car changes speed and the drone doesn't.

Both drones have a good GPS signal here. A real metal roof would block a lot of it.

## What's in here

- `flights/fly_car.py` starts SITL and flies the cases. `flights/lib/car.py` is the drone, the cabin, its walls and its air. It also needs the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib)
- `data/` the two flight logs used in the video, and `pile.npz` from the [grapes](../grapes) short
- `shorts/ck.py` the car, the road and the beach. `shorts/gk.py` the drone and the bear. `shorts/car.py` the shots and captions
- `shorts/car_song.py` the song and the sounds, `sound/` what it's made with. `shorts/beatcheck.py` checks that the beat never breaks

## Run it

```
cp -r ../round21_kit ~/car && cp shorts/*.py ~/car && cp -r data sound ~/car && cd ~/car
bash setup.sh && . ./env.sh
$PY -c "import cv2; cv2.imwrite('tex/clouds_soft.png',cv2.GaussianBlur(cv2.imread('tex/clouds_golden.png',-1),(0,0),5.5))"   # softer sky
$PY car.py still 2.06,15.9
$PY car.py make && $PY car.py finish
```

About 7 hours on 4 CPU cores. `make two lurch` draws only those shots, so two machines can share it.

## What's staged

- The bear, the beach, the dust in the air, and the bear picking the drone up and letting it go.
- The car is drawn cut open on one side. In the simulation every window is shut.
- GPS on is shown about 3 times slower, the part with the pin 2 to 3 times slower, the rest is real speed.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only. Don't try it in your car.
