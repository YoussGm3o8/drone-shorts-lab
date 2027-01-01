# Grab a flying drone

One short in five versions, drawn with the [round 21 kit](../round21_kit). A bear grabs a hovering 249 g drone in a boxing ring and tips it. Why does it fight back harder and harder?

It can't feel that it's being held, it only knows it's tilted. ArduPilot's rate controller adds up the error over time (the I term), and the tilt doesn't go away, so the sum keeps growing until it reaches its limit.

The flight is ArduCopter 4.7.3 SITL on my own 249 g quad, in LOITER with the sticks in the middle:

| Moment | Twist on the paws | Motors, turns a second (top speed 223) |
|---|---|---|
| held level | 0 | all 150, exactly like a hover |
| .6 s after the tilt | 93 mNm | low side 191, high side 116 |
| 1.0 s | 116 mNm | 200 and 107 |
| 1.5 s | 145 mNm | 208 and 87 |
| 2.0 s and later | 167 mNm, 1.8 times the first | 213 and 68 |
| let go | 0 | tips 29 degrees the other way in .4 s, gets 1.95 m away, flies back by itself |

More flights, other angles and other modes are in [flights](flights).

## Mine, not ArduPilot's

The simulator has no hand, so I wrote one: a stiff spring and a damper on where the drone is and on how it's tilted, holding the body from below, let go in one step. It doesn't change the air around the propellers.

This is ArduPilot holding a spot by GPS. Other brands can behave differently.

## What's in here

- `flights/fly_grab.py` starts SITL and flies one grab. `flights/lib/hold.py` is the hand. They also need the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib) and [round21_kit/lib10](../round21_kit/lib10), both copied into `flights/lib`
- `data/fp.npz` the flight used in the video
- `shorts/grab.py` the shots, `shorts/ringside.py` the ring, the crowd and the bear, `shorts/bk.py` the drone, `shorts/arrows.py` the arrows, `shorts/grabwords.py` the words
- `shorts/grab_song.py` is the song and the sounds, `sound/` is what they are made with. `shorts/versions.py` puts the five versions together, `shorts/grabcover.py` draws the covers

## Run it

```
bash shorts/setup_grab.sh ~/grab && cd ~/grab && . ./env.sh
$PY grab.py make            # the shots
$PY versions.py ABCDE       # the five films with their sound
$PY grabcover.py A 1.4      # a cover
```

About 7 hours on 4 CPU cores.

## What's staged

The bear, the ring, and the bear going down. In the simulator nobody gets hit, the drone leaves sideways. The tilt, the close look and the motors from above run at about half speed, and so does the opening of version B. The propellers are drawn turning slower than real ones.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only. Don't grab a real drone in the air, propellers cut fingers.
