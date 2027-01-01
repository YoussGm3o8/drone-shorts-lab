# Rules, written before the counted flights (Jan 1 2027)
- Same 5 inch drone (581 g) every time, ArduPilot Copter 4.7.3 in the simulator, holding its spot by GPS 2 m up, nose to the jet, straight behind the inner right engine. Distance is drone to engine.
- A 3 m wire fence stands 20 m behind the drone. Wind goes through it, a drone does not.
- The jet goes from idle to full take off power in 5 seconds and stays there 10 seconds.
- Alive = still flying when those 15 seconds are over. Dead = it hit the ground or the fence. Blown over the top of the fence and still flying counts as alive.
- 100 flights at each distance, in this order: 300 250 225 200 175 150 125 100 75 50 25 m. New gusts every flight, never the same twice (seeds from 500000, not used in any trial).
- The percentage on screen is the count out of 100. No flight gets thrown out. If one doesn't start, it is flown again with the next unused seed and listed here.
- The five distances in the video: 300, 200, 175, 150 and 50 m, picked from small trials before these flights.
