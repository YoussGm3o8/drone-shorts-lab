# Same drone, same brick, four spots: the rules, written before the first flight
Frozen Jan 1, 2027. Anything changed afterwards gets listed at the bottom with the reason.

Drone: Holybro X650 kit as sold. 2000 g without battery, 750 g battery (both from Holybro's page), 650 mm from motor to motor. T-Motor MN4014 KV330 with 15 inch propellers at 22.2 V: 1920 g of thrust each at full throttle, 6000 rpm, 264 W (T-Motor's test table). So 2750 g of drone with 7680 g of thrust, and Holybro says it carries 3.5 kg with this battery.
Brick: an ordinary house brick, 215 x 102 x 65 mm, 2.3 kg (NBS listing of a clay facing brick).
My own guesses, not from a page: the turning inertia of the bare drone (.055, .055, .095 kg m2), legs 27 cm, air drag, motors needing 50 ms to follow.

Spots (from the middle of the drone, forward, right, down, in m):
1. under: (0, 0, .10), strapped to the belly
2. rope: 1 m rope from the belly, brick starts flat on the podium between the legs
3. top: (0, 0, -.10), strapped on the top plate
4. arm: under the front right arm, middle of the brick 25 cm out (the motor is at 32.5 cm)

Flight, the same for all: ArduCopter 4.7.3, tuned on the drone with NO brick and never told about it. Takes off from a 1 m podium, climbs to 2.5 m over it in GUIDED, hovers 6 s, LOITER with the stick full forward 2 s, full back until it stands still, hands off 5 s. Stock speed and lean limits.
Crash = any part but the legs (or the brick on its rope) touches podium or floor, or it tips past 90 degrees.
Left out: the air from the propeller hitting the brick under the arm (would only make 4 worse), battery sag, bending arms.
Repeats: 5 per spot, brick moved by up to 1 cm and its weight by up to 3 percent, each at random from the repeat number.
If the result is not "only one crashes", the hook changes, not the flight.

Changes after the first flights: a propeller that touches the podium or the floor now breaks and stops pushing. It only matters after the crash, so the fall looks like a real one. All counted flights were flown again with it.
