# THROW mode

Short: "I threw my drone with the motors off"

`python throw.py easy 75 14 0` and `python throw.py spin 75 10 1.2` (up force N, forward force N, roll torque N m; pitch torque is half the roll torque)

- The drone is armed in THROW mode with default THROW settings.
- The throw is a world-frame force and torque on the base link for 0.25 s, applied by the Director plugin at t = 62 s.

Result in the video: the easy toss is caught 0.2 s after release. The tumbling toss is fully upside down when the motors start, upright 1.1 s after release, and drifts 16 m before braking.
