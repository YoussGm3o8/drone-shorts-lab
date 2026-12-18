# Overloaded drone: no load, +1.5 kg, +2.5 kg

Short: "Same drone. More weight each time."

```
python fly.py heavy 0 0
python fly.py heavy 15 1.5
python fly.py heavy 25 2.5
```

Run from `round7/`. The flight code is the `heavy()` function in [`fly.py`](../../fly.py), and the video is [`video/s_heavy.py`](../../video/s_heavy.py).

- A fixed payload (1.5 kg or 2.5 kg) is welded under the frame (`lib/r7.py` `add_fixed_payload`).
- Same mission each time in GUIDED: take off to 8 m, dash 25 m north, climb 6 m, then a 180° yaw at 90°/s.

Result in the video: No load hovers at 58% throttle. +1.5 kg needs 86%, wanders 6.5 m off the path and sinks 2.2 m in one slow turn. +2.5 kg maxes the motors and never leaves the grass.
