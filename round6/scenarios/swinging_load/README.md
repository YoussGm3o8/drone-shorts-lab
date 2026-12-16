# Swinging load: default vs aggressive waypoint tune

Short: "Same drone, same box, faster tune. 122 degree swing."

`python swinging_load.py def 10 2.5 1`, `agg 15 6 10`, `gen 5 1 1` (WP_SPD, WP_ACC, WP_JERK)

- `sim.slung_model()` adds a rigid 3 m line (30 g) with ball joints at both ends and a 0.35 kg box to the stock iris. The drone starts on a stand so the line hangs straight.
- Takeoff to 4 m in GUIDED, then one 35 m move. The controller is not told about the load.

Result in the video: default never swings past 34 degrees. Aggressive reaches 122 degrees (over the top of the drone) and is still swinging 19 s later. Gentle stays under 13 degrees.
