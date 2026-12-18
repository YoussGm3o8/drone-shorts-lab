# Auto-land on a sloped roof: 10°, 25°, 35°

Short: "Auto-land on a sloped roof"

```
python fly.py roof 10 10
python fly.py roof 25 25
python fly.py roof 35 35
```

Run from `round7/`. The flight code is the `roof()` function in [`fly.py`](../../fly.py), and the video is [`video/s_roof.py`](../../video/s_roof.py).

- A house with a single-slope roof (friction 0.6) at each pitch.
- The drone flies 4 m above the middle of the roof in GUIDED, then switches to LAND.

Result in the video: 10°: it grips, the motors stop, it stays put. 25° and 35°: it touches down, but never detects a landing, so the motors stay on and it slides about 4 m down the roof and off the edge.
