# Fake GPS

Short: "I spoofed my drone's GPS. It flew into a tree."

`python gps_spoof.py jump` and `python gps_spoof.py drag`

- The drone holds 6 m in GUIDED. Default EKF3 settings, one GPS, no other position source.
- The fake GPS is ArduPilot's own `SIM_GPS1_GLTCH_Y` parameter (a longitude offset in degrees). The script writes it 10 times a second, converting metres with `1 / (111320 * cos(lat))`.
  - `jump`: the offset steps from 0 to 40 m, 3 s in
  - `drag`: the offset grows at 1 m/s from 3 s in
- The trees are collision shapes (`sim.crown_tree`) matching what you see in the video.

Result in the video: the jump is flagged as a GPS glitch in 1.3 s, then accepted 11 s later, and it flies 40 m into a tree at 35 km/h. The drag gives no warning and it ends up 19 m away, in a tree.
