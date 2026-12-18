# Power line strike

Short: "Drone cam, 28 km/h. Spot the danger?"

```
python fly.py wire hit
python fly.py wire clear
```

Run from `round7/`. The flight code is the `wire()` function in [`fly.py`](../../fly.py), and the video is [`video/s_wire.py`](../../video/s_wire.py).

- Two poles 80 m apart with three 2.4 cm wires at 8 m, 30 m east of takeoff (`lib/r7.py` `power_line`).
- `hit` flies east at 8 m/s (WP_SPD) at wire height. `clear` flies the same path 3 m higher.

Result in the video: The wire catches the frame at 28 km/h, the drone flips and falls 8.3 m, landing upside down in the grass.
