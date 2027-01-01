# The flights behind "A drone with 0 to 100% soft arms"

Flown Jan 1, 2027. ArduCopter 4.7.3 in SITL, talking over the JSON interface in lock step to a 1.5 kg drone in MuJoCo. Only the arms change, the controller is never retuned. RULES.md was written before the first flight and says what each percent means.

| round | arm stiffness EI | what happened |
|---|---|---|
| 0% (carbon tube) | 93 N m2 | flies, arms bend 1 degree at most, all the push goes up |
| 33% | .45 | flies, arms bend about 14 degrees (4 to 22), the body rocks 7 degrees each way about 12 times a second, 96% of the push goes up |
| 67% | .224 | flies every time, arms flap about 9 times a second between 0 and about 100 degrees, 71 to 73% of the push goes up |
| 100% (pool noodle) | .15 | never flies. At full power on the ground the arms fold 80 to 118 degrees and 3 to 57% of the push goes up. It hops .19 to .80 m and ends up on its back in 4 of 5 runs |

Repeated with finer time steps, same story.

Not in the model: propellers don't break and don't touch each other, air does not push on the foam, and the foam's damping (loss factor .2) is a guess. A real one would break its propellers in the 67% and 100% rounds.

Files in ../data (200 rows a second, 80 columns: time, position N E D, quaternion w x y z, motor turns per second x4, thrust N x4, arm tilt deg x4, 60 joint angles): t0, t33, t67, t100 are the flights in the short, s3_100 and s4_100 two more noodle runs.
Run one: see go.sh and fly_soft.py. It needs an ArduPilot 4.7.3 SITL build and mujoco.

Noodle numbers: thefoamfactory.com, polyethylene foam data sheet (1.7 lb/ft3, 7 psi at 25% squash). Real soft drones for background: arXiv 2511.05426 and 2604.00496.
