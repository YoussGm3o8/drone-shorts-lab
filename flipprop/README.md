# One propeller upside down

One short in five versions, drawn with the [round 21 kit](../round21_kit). A 249 g drone gets one propeller mounted upside down. It takes off, goes 36 km/h and turns right. Then full left stick puts it on the ground.

Every flight is a real ArduCopter 4.7.3 SITL run on my own 249 g quad. n is a propeller the right way up, u is upside down on the same motor turning the same way, b is a motor turning backwards. Order: front right, back left, front left, back right.

| Propellers | What happened |
|---|---|
| nnnn | full stick right and left, stays at 2.5 m |
| nnun (the video) | leans 13 degrees at takeoff and catches itself. Full stick right: 430 degrees in 4 s, stays at 2.5 m. Full stick left: on the ground after about 2 s |
| nnun, forward | 36 km/h at 1.5 m |
| nnun, slow left turn | fine up to about 34 degrees a second |
| nnun with 36% or 56% lift instead of 44% | same: right is fine, left ends on the ground |
| bnnn | never leaves the ground, tips over |

## Upside down isn't backwards

- **Upside down, same motor:** turning a propeller over doesn't change which way its screw goes. It still pushes air down and the drone up, only badly, because the curve and the sharp edge of the blade are the wrong way round.
- **Motor turning backwards:** now it pushes the drone down.

## Why only left

A drone turns left by speeding up the two propellers that turn clockwise. The upside down one is one of those two. It already turns 200 times a second to hover, where the others do 132 to 167, and its motor stops at 223. So the flight controller slows the other pair down to 119 instead, and all four together push 197 g. The drone weighs 249 g. With one of the other two propellers upside down, right is the bad side.

## What is calculated, not measured

- **Lift:** 44% at the same speed, for almost the same drag on the motor. That's a Gemfan 8038 run in reverse on a test stand, 3.4 N against 7.8 N, from [Bucki, Tang and Mueller, UC Berkeley](https://arxiv.org/pdf/2103.16632), Table I. To the air that is the same as turning it over. The propeller in the video is smaller, so I also flew the ends of the 36 to 56% that a [Toronto team](https://climb.mie.utoronto.ca/pdfs/li2025highpayload.pdf) measured on 3 to 4 inch ones. [One maker's test](https://www.tytorobotics.com/blogs/customer-stories/how-much-thrust-does-uav-prop-make-backwards) lost only 26%, and I didn't fly that.
- **Top speed of the motors:** 223 turns a second is what my 249 g quad has, not a specific real drone.

The simulator has no vibration, heat or broken parts.

## What's in here

- `flights/fly_flip.py` starts SITL and flies one case. `flights/lib/flip.py` is the drone. `flights/trim.py` works out which mixes can hover at all, `flights/trace.py` prints what happened, `flights/logs/` is what each flight said. They also need the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib)
- `data/` the flight logs used in the video, and `pile.npz` from the [grapes](../grapes) short
- `shorts/flip.py` the shots, `shorts/fk.py` the drone, the court and the transmitter, `shorts/gk.py` the bear, `shorts/flipwords.py` the words and arrows
- `shorts/flip_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/versions.py` puts the five versions together, `shorts/flipcover.py` draws the covers

## Run it

```
cp -r ../round21_kit ~/flip && cp shorts/*.py ~/flip && cp -r data sound ~/flip && cd ~/flip
bash setup.sh && . ./env.sh
$PY flip.py make
$PY versions.py ABCDE
```

About 7 hours on 4 CPU cores.

## What's staged

The bear, the court, and flying that low on purpose. The fall in version B is slowed down about 3 times. The propellers are drawn slower than they turn, so you can see which way they go.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples, VSCO 2), the rest is made in code.

Simulation only. If a propeller is on upside down, take it off and turn it over.
