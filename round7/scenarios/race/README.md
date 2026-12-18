# Lean race: 30°, 45°, 60° max tilt

Short: "Same drone. Full stick. Only the max tilt differs"

```
python fly.py race 3
```

Run from `round7/`. The flight code is the `race()` function in [`fly.py`](../../fly.py), and the video is [`video/s_race.py`](../../video/s_race.py).

- Three identical quads with body drag on (`sim.iris_model(..., drag=True)`), 6 m apart. The video draws them 2.4 m apart so the camera can sit close; that is a render offset only, the flights are unchanged.
- `ATC_ANGLE_MAX` is 30°, 45° and 60°.
- All take off to 12 m in GUIDED, switch to ALT_HOLD, then get full forward stick (RC override, pitch channel at 1000) for 14 s.

Result in the video: 60° leans hardest and jumps ahead, then drops to about 1.4 m off the grass before ALT_HOLD cuts the lean to hold its height. All three top out near 63 km/h and the 45° drone wins by a few metres.
