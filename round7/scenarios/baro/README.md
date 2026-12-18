# Barometer drift: baro height vs GPS height

Short: "The pressure sensor drifts. One drone flies itself into the ground"

```
python fly.py baro baro
python fly.py baro gps
```

Run from `round7/`. The flight code is the `baro()` function in [`fly.py`](../../fly.py), and the video is [`video/s_baro.py`](../../video/s_baro.py).

- Both drones hover at 10 m in GUIDED.
- Then `SIM_BARO_DRIFT` is set to 0.6 m/s on both: ArduPilot's own simulated barometer drift.
- `baro` uses the default height source (barometer). `gps` sets `EK3_SRC1_POSZ 3` so the EKF takes its height from GPS.

Result in the video: The baro drone believes it is climbing, so it flies itself down. It reaches the grass 22 s after the drift starts while it still reports 10.3 m. The GPS drone holds 10.0 m.
