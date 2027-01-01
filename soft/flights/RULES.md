# Soft arms, rules written before any flight (Jan 1, 2027)

One drone, one controller setup (never retuned between rounds), only the four arms change.

- Drone: 1.5 kg, motors 30 cm from the middle, 10 inch propellers, thrust to weight 3, motor + propeller + mount 75 g at each tip.
- Arm: the last 25 cm of it bends, the 5 cm next to the body is clamped. Long enough that a real pool noodle bends under this drone's own thrust.
- 0%: round carbon tube, 16 mm outside, 14 mm inside, E = 70 GPa -> EI = 93 N m2.
- 100%: a real pool noodle, 63.5 mm outside with a 20 mm hole, polyethylene foam at 1.7 lb/ft3. Data sheet (thefoamfactory.com, polyethylene foam table): 7 psi at 25% squash -> 48 kPa / .25 = 0.19 MPa. At hover thrust the root of the arm works at about 20% strain, so the 25% number is the right one to use. EI = 0.19e6 * 7.9e-7 = 0.15 N m2.
- In between, percent = how far the arm bends under the same push, compared with the noodle: 33% bends a third as far, 67% two thirds. EI = 0.15 / 0.33, 0.15 / 0.67. (bend = 1/EI, plus the tube's own tiny bend)
- Damping of the foam: loss factor 0.2 (guess for soft PE foam), tube 0.02, mixed the same way as the bend.
- Arm = 5 stiff pieces joined by springy joints (up/down, sideways, twist), MuJoCo. Thrust follows the motor wherever it points.
- Same flight for all: arm the motors, take off in the self levelling mode with the same stick, hover at 2 m, then one stick nudge.
- If the result does not fit the script, the script changes.
