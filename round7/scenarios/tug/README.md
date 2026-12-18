# Tug of war: 30° vs 45° max tilt

Short: "Two drones, one rope: which one wins?"

```
python fly.py tug 30v45 30 45
```

Run from `round7/`. The flight code is the `tug()` function in [`fly.py`](../../fly.py), and the video is [`video/s_tug.py`](../../video/s_tug.py).

- Two identical quads joined by a 4 m rope (a rigid line with ball joints at both ends, attached with a DetachableJoint, see `lib/r7.py` `add_tether`).
- The only difference is `ATC_ANGLE_MAX`: 30° on one, 45° on the other.
- Both take off to 6 m in GUIDED, then both are sent a 12 m/s velocity target away from each other for 40 s, far beyond what they can reach, so each one pulls as hard as its tilt limit allows.
- The tethered pair steps slowly in the sim, so it waits up to 900 s for the EKF to be ready.

Result in the video: The 45° drone wins and drags the other one about 128 m at about 14 km/h. It pays for it in height: it sinks from 6 m to about 3.5 m while leaning up to 70°.
