# What counts, written down before the flights that count
Written Jan 1 2027, after trying out the simulator on a few flights (seeds 1 to 3) and before the big runs (seeds 11 and up).

**FPS** here = how many times a second the flight controller's control side runs: read where the drone is and how it leans, work out the correction, set the four motors. Between two looks the motors keep the last command. Sensors and the position estimate keep running at the normal rate. Shipped ArduCopter runs all of it 400 times a second. The change is brain_rate.patch, four small edits.

**Same for every number:** the 249 g drone, its tune (the one the other shorts use), the pilot's sticks, the room, the air. Nothing is tuned for a number.

**Flies:** it hovers normally, then the number drops to N, and it must stay up for 15 seconds without touching the floor or tipping past 70 degrees. 20 flights a number (motors up to 3 % uneven, balance up to 2 mm off, small swirls in the room air). "Flies" means 20 of 20. Also from the ground: take off with N already set.

**Takes the hit:** a tennis ball (57 g, 6.7 cm) at 3 m/s on or next to a motor, from 8 directions, 6 flights each, 48 hits a number. It may tip as far as it likes, it must not touch the floor. "Takes the hit" means 48 of 48.

**Shown in the video:** the lowest number that does both, next to 400. If 400 doesn't take every hit, the video can't say it does.
