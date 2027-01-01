# Grabbed drone, the flights

ArduCopter 4.7.3 SITL on its JSON link, 249 g drone, own physics (lib/hold.py on top of quadp.py). LOITER with the sticks in the middle. Motor 1 front right, 2 back left, 3 front left, 4 back right.

The hand is our own model, ArduPilot's simulator has none: a spring and a damper on where the drone is (500 N per metre) and on how it's tilted (2.5 Nm per radian), holding the body from below, never more than 25 N and 1.2 Nm. It takes hold of a hovering drone, tips it in .6 s, keeps it there, then lets go in one step. "Push" below is how hard the hand has to twist to keep the drone where it is.

The film's flight (fp.npz in data/, printed in film_flight.txt), nose tipped up 30 degrees. The drone bends the grip back a little, so it really sits at 28, then 26 degrees.

| Moment | Twist on the hand | Motors, turns a second (top speed 223) |
|---|---|---|
| held level, 2.5 s | 0 | all 150, exactly like a hover |
| .6 s after the tilt | 93 mNm | back 191, front 116 |
| 1.0 s | 116 | back 200, front 107 |
| 1.5 s | 145 | back 208, front 87 |
| 2.0 s | 167 (1.8 times the first) | back 213, front 68 |
| 3.2 s | 167, it stays there | back 213, front 66 |
| let go | 0 | 29 degrees the other way after .4 s, 1.95 m away after 1.6 s, up to 2.25 m/s, passes its spot at 3.0 s and settles by about 6 s. Loses 3 cm of height, never touches the ground |

Why it grows: ArduPilot's rate loop adds up the error over time (the I term). The tilt doesn't go away, so the sum keeps growing until it reaches its limit.

Other flights:
| Flight | Result |
|---|---|
| rolled instead of nose up, left, right, nose down | same numbers, 1.85 to 1.93 m |
| 15 degrees, 3 s | 58 to 144 mNm, 2.15 m |
| 20 degrees, 4 s | 71 to 153 mNm, 2.09 m |
| 30 degrees, let go after 1.2 s | 130 mNm, 19 degrees the other way, .74 m |
| 20 degrees, let go after 1 s | 11 degrees the other way, .34 m |
| GUIDED instead of LOITER, default gains | the same push, 1.9 and 1.5 m |
| ALT_HOLD, 30 degrees | the same push, but it isn't holding a spot, so it drifts away for good |
| 45 degrees and more | after about 2 s ArduPilot takes it for a crash and stops the motors ("Crash: Disarming") |
| pulled 30 cm sideways, level | it pushes back, but only 41 mNm after 4 s |

Run one: python fly_grab.py <tag> <instance> LOITER p 30 3.3 . Needs ArduCopter 4.7.3 built for SITL.
npz P columns: time, pos (3, down is plus), quaternion (4), speed (3), rates (3), pwm (16), rps (30 to 33), thrust in N (34 to 37), held (38), hand angle (39), hand force (40 to 42), hand twist (43 to 45).
Not in there: the propeller guards' or a hand's effect on the air, ground effect, broken parts.
