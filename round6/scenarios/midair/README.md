# Head on: no avoidance vs ADS-B avoidance

Short: "Two drones, head on, same height. Then with avoidance."

`python midair.py 0 0.1` (no avoidance) and `python midair.py 1 0.1 ../../params/avoid.parm`

- Two SITL instances in one Gazebo world, 60 m apart, both at 10 m (the second argument is a 0.1 m height offset), flying GUIDED straight at each other.
- `relay()` simulates ADS-B: it reads each drone's `GLOBAL_POSITION_INT` and sends it to the other drone as `ADSB_VEHICLE`.
- Avoidance settings are in `params/avoid.parm` (ADSB_TYPE 1, AVD_ENABLE 1, AVD_F_ACTION 2 = climb or descend, AVD_F_DIST_XY 8, AVD_F_DIST_Z 4, AVD_F_TIME 10, AVD_W_DIST_XY 25, AVD_F_RCVRY 1, WPNAV_SPEED 800).
- After avoiding, the drone goes back to GUIDED and the script re-sends its target.

Result in the video: closing at 71.5 km/h. Without avoidance they collide. With it, it reacts with 49 m between them, one climbs, one descends, and they pass 4.6 m apart.
