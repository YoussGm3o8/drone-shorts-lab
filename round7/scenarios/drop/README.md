# Payload drop: autopilot vs fixed throttle

Short: "Two drones drop 1 kg at the same moment"

```
python fly.py drop auto
python fly.py drop manual
```

Run from `round7/`. The flight code is the `drop()` function in [`fly.py`](../../fly.py), and the video is [`video/s_drop.py`](../../video/s_drop.py).

- A 1 kg box hangs under each drone on a DetachableJoint, released by a message on `/drop`.
- Both hover at 10 m for 25 s first, so ArduPilot learns the hover throttle with the load.
- `auto` stays in GUIDED through the release. `manual` switches to STABILIZE with the throttle stick frozen at hover (RC override), so nothing adjusts the throttle after the drop. It goes back to ALT_HOLD 5 s later.

Result in the video: The autopilot drone rises 16 cm and settles back. The fixed throttle drone rockets up 16.5 m in 5 s. The box takes 1.8 s to reach the grass.
