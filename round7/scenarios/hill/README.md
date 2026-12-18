# Hill: height above takeoff vs height above ground

Short: "Two drones, both told to fly at 12 m"

```
python fly.py hill fixed
python fly.py hill terrain
```

Run from `round7/`. The flight code is the `hill()` function in [`fly.py`](../../fly.py), and the video is [`video/s_hill.py`](../../video/s_hill.py).

- A 28 m ridge built as a mesh (`lib/r7.py` `hill_mesh`), with the drone spawned on the ground at the origin.
- Both fly 160 m east at 12 m and 5 m/s, sent as GUIDED global position targets.
- `fixed` uses `MAV_FRAME_GLOBAL_RELATIVE_ALT_INT` (12 m above takeoff). `terrain` uses `MAV_FRAME_GLOBAL_TERRAIN_ALT_INT` with a downward rangefinder (`RNGFND1_TYPE 10`, MAVLink, `lib/rfnd.parm`) that the script feeds from the true Gazebo pose and the known ground shape.
- The two flights are separate runs over the same ground. The video draws the terrain-following one 4 m to the side so both fit in one shot, and adds a side-view inset of the ridge profile with both paths.
- Climb and descent limits are the same for both (`WP_SPD_UP 6`, `WP_SPD_DN 4`, `WP_ACC_Z 3`).

Result in the video: The fixed height drone flies into the slope 33 m in. The rangefinder drone makes it over, but lags: it gets down to 4.3 m above the ground on the climb and 20 m over the top. At 5 m/s it can't follow this slope closely.
