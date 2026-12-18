# Compass mounted backwards: GSF on vs off

Short: "Both drones have the compass mounted backwards"

```
python fly.py compass wrong
python fly.py compass nogsf
```

Run from `round7/`. The flight code is the `compass()` function in [`fly.py`](../../fly.py), and the video is [`video/s_compass.py`](../../video/s_compass.py).

- The compass is physically turned 180° (`SIM_MAG1_ORIENT 4`) while `COMPASS_ORIENT` still says normal, one compass only (`lib/mag180.parm`).
- `wrong` keeps the EKF's backup yaw estimator (GSF) on, as by default. `nogsf` turns it off (`lib/nogsf.parm`).
- Each drone takes off to 8 m, flies 20 m north in GUIDED, then is put in LOITER with sticks centred for 110 s.
- `python fly.py compass ok` is the same flight with a correct compass, used to check the setup.

Result in the video: With GSF on, ArduPilot does an emergency yaw reset 5.3 s in and flies its mission normally (it ends 6 cm from its target). With GSF off, every correction pushes it further out: it reaches 77 km/h, hits the grass at 75 km/h and ends 342 m from home.
