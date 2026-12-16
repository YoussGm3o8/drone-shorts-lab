# Landing on a moving truck

Short: "Landing a drone on a truck doing 29 km/h"

`python truck.py track 8`

- The truck is kinematic: the Director plugin drives it at 8 m/s and sends its position over UDP at 50 Hz (standing in for a GPS beacon on the truck).
- The drone takes off to 8 m in GUIDED and waits over the road.
- `script()` is the landing loop. Every 20 ms it sends `SET_POSITION_TARGET_LOCAL_NED` with position and velocity:
  - target is the pad centre (1.2 m behind the truck's origin) with a 50 ms lead, and the truck's speed as feed-forward velocity
  - stays at 8 m until within 3 m sideways, then steps down 0.6 m at a time
  - once within 0.6 m and close to the bed it goes to a final descent at 0.6 m/s
  - disarms when it is 12 cm above the bed
- `python truck.py land 8` is an extra run (not in the video): plain LAND mode as the truck passes underneath.

Result in the video: touchdown 32 cm from the pad centre, descending at about 0.9 m/s, truck at 28.8 km/h.
