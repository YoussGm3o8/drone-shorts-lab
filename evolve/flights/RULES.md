# The race, written down before the first generation was flown
Frozen 2026-12-31 22:48 UTC. Only an ordinary quad (motors at 11 cm, X shape) had been flown until now: it was used to set the sticks and the tune, which are the same recipe for every drone.

**What "flies best" means:** the drone that gets furthest down the field in 5 seconds.
Every drone takes off (3 s of full up stick, 2 s to settle, about 13 m up), then gets full forward stick. The clock starts there. Score = metres down the field after 5.0 s. Touch the ground and the score is where it touched. Never take off, or fly backwards: 0. Nothing else counts: not looks, not symmetry, not weight, not battery.

**The first 100:** 3 to 8 motors each (equal chances), at random places within 30 cm of the middle, each spinning a random way. The only checks: propellers may not touch each other or the body. The battery and the body are always in the middle, pointing forward.

**Next generation:** the best 10 stay as they are. Each also gets 9 copies with small changes: every motor moves a little (random, 2 cm), and 1 in 10 copies gains a motor, 1 in 10 loses one, 1 in 10 has one motor turned to spin the other way. All 100 fly again, with new gusts, including the 10 that stayed.
Limits: motors stay within 35 cm of the middle. At most 8 motors: eight at full power (8 x 36.8 A = 294 A) is about what the battery's label allows in a burst (240C x 1.3 Ah = 312 A).

**How long:** 30 generations. The run with seed 1 is the one in the video, whatever it shows. Seeds 2 and 3 are flown as well, to see if the answer is luck.

**Same software for everyone:** ArduCopter 4.7.3 with one parameter list. The motor mixer and the gains are computed from each drone's own layout by one formula (in fly.cpp).

Nobody tells the drones that symmetry, four motors or anything else is good.
