# Rules, written before the first flight that counts (Jan 1, 2027)
Question: two identical drones at the same height, motors cut at the same moment, one hovering, one flying flat out and level. Which one touches the ground first, and by how much?

- Drone: 249 g, 21 cm between motors. Height 100 m, lean limit 50 degrees when flat out, height held by ArduCopter until the cut.
- Counts as a fair run: height at the cut within 0.3 m of the other, climb or sink under 0.3 m/s.
- Time runs from the moment the motors lose power to the first touch of any part.
- Before this I had tried a quick fall sum without ArduPilot (lib/fallair.py). It had the fast one first in most cases, and the other way round when the drone tumbles freely. So these rules are not blind, and that is why the cases that could flip it are listed below and get flown too.
- Main case, picked because each number has a source: drag by angle from the wind tunnel table of a 300 g drone (CEAS 2023), propellers left turning freely (+75%, the lower figure in that paper), air pushing 9 mm above the middle because the propellers sit on top. Real drones dropped from 1,200 m by rctestflight fell belly down, bobbing and weaving, with their propellers turning backwards.
- 6 falls each. The film may only say "the X one lands first" if all 36 pairs agree. Otherwise the film says "it depends".
- Then the same with: propellers standing still, air pushing 3 mm above the middle, air pushing exactly at the middle, plate lift added, 50 m, and no air at all. Whatever flips the answer is named in the notes and in the description.

# Rules, second version (Jan 1, before any flight that counts)
Two test flights (results_tests.jsonl, hover 8.59 s, fast 8.81 s) showed two faults, so the rules above were never used:
1. The shared drone model slows any swinging by an amount sized for a 1.5 kg drone. On 249 g that's far too much, and my quick sum had the opposite fault, far too little. Who lands first hangs on exactly this. Now every propeller and the body feel the air at their own spot, so it follows from the published drag (lib/fall4.py, lib/drop4.py).
2. The stick was let go before the motors stopped, so the "fast" drone had begun to brake. Now it stays pushed.

The new sum (sweep4.py, 300 drones a line) says it's close: the hovering one is usually first by about .2 s, and about 1 in 5 goes the other way. So one drone isn't enough, and "X lands first" on its own would be too much.

- 20 different drones, drawn by lib/drop4.py make(): where the weight sits, free or stuck propellers, lift and so on, each inside its published or plausible range. Each one falls twice from 100 m: once from a hover, once flat out. 40 flights, all of them count.
- The film gives the count ("N of 20") and the middle gap. Only if one side wins 14 or more may it say that one "usually" or "mostly" lands first. From 7 to 13 it says coin flip.
- The pair it shows is the one with the gap nearest the middle one, and the description says so.
- Plus two pairs with the air switched off during the fall, for the school answer.
