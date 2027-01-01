# How long does a drone last behind a jumbo jet?
Real ArduCopter 4.7.3 (commit d9c5097) in its simulator, flying a 581 g racing drone by GPS, 2 m up, nose to the jet, straight behind an inner engine. The jet goes from idle to take off power in 5 seconds and stays there for 10. 100 flights at each distance, every one with its own gusts. The rules were written first (RULES.md, frozen.sha) and no flight was thrown out.

## Result
| Distance behind the engine | Average wind at its spot, 2 m up, jet at full thrust | Lived | Hit the fence | Hit the ground | Same 100 flown again |
|---|---|---|---|---|---|
| **300 m** | 63 mph | **100 of 100** | 0 | 0 | 100 |
| 250 m | 71 mph | 100 | 0 | 0 | 100 |
| 225 m | 76 mph | 99 | 1 | 0 | 99 |
| **200 m** | 82 mph | **89** | 10 | 1 | 89 |
| **175 m** | 89 mph | **51** | 41 | 8 | 50 |
| **150 m** | 99 mph | **5** | 81 | 14 | 6 |
| 125 m | 111 mph | 3 | 76 | 21 | 3 |
| 100 m | 126 mph | 2 | 78 | 20 | 2 |
| 75 m | 151 mph | 1 | 80 | 19 | 0 |
| **50 m** | 205 mph | **1** | 78 | 21 | 0 |
| 25 m | 366 mph | 0 | 85 | 15 | 0 |

Bold rows are in the video. The video uses the counted flights (data/counted_a.jsonl), not the repeat (data/repeat_a.jsonl).

- Close in, the drone is gone before the jet reaches full thrust. At 50 m it was in 105 to 125 mph when it left its spot, which is why the video says over 100 mph there.
- Lived means still flying when the 15 seconds are over. A 3 m wire fence stands 20 m behind the drone.
- From 125 m in, nobody lived by holding its spot. Every survivor was thrown over the top of the fence and kept flying. At 150 m that is one of the five.
- **The 1% at 50 m is one flight of 100 (seed 509086).** ArduPilot and the physics run as two programs, so the same gusts never give exactly the same flight. The repeat gave 0 of 100. That one seed flown 8 more times lived 4 times. So read it as "about one in a hundred, or less".

## The jet's wind (my own part, not ArduPilot's)
ArduPilot has no jumbo jet. This is in `fly.cpp`, block "the jet":
- **Engine:** four GE CF6-80C2B1F at take off, 257.6 kN and 802 kg/s each. A published table gives 58,000 lb and 1,764 lb/s, which is 258 kN and 800 kg/s: https://booksite.elsevier.com/9780340741528/appendices/data-b/table-2/default.htm
- **How it slows down:** the free jet formula of Kleinstein and Witze, the one in the US DOT Volpe jet blast model: https://rosap.ntl.bts.gov/view/dot/9528/dot_9528_DS1.pdf
- **How it spreads:** half speed radius 0.094 times the distance, bell shaped (Pope, Turbulent Flows). Four engines and their mirror images in the ground are added by momentum.
- **Gusts:** 28% of the local wind along the jet, 25% across, from the classic round jet measurements of Wygnanski and Fiedler, 1969 (https://doi.org/10.1017/S0022112069000358, only the abstract is free, the numbers are the ones usually quoted from it). Small gusts differ from propeller to propeller.

Against published numbers:
| Distance | Here, 2 to 4 m up | Published |
|---|---|---|
| 100 ft | 303 to 227 mph | over 230 mph, Boldmethod with Boeing's data: https://www.boldmethod.com/learn-to-fly/maneuvers/taxi-behind-jet-blast/ |
| 200 ft | 176 to 150 mph | 150 mph, AviationPros |
| about 75 m (35 m behind the tail) | 151 to 134 mph | 160 mph, Boeing's number for a 747 at take off power, in TSPWG 3-260-02.07-3: https://www.wbdg.org/FFC/DOD/STC/tspwg_3-260-02_07-03.pdf (the tail is roughly 40 m behind the inner engines, my estimate) |
| 1,600 ft | 44 mph | 30 to 35 mph, UFC 3-260-01: https://buildingcriteria1.tpub.com/ufc_3_260_01/ufc_3_260_010271.htm |

So it's about right from 75 m on, and a bit strong far out (nothing here slows down along the ground). That means a real one might do a little better than these percentages in the first rounds, not worse.

## Not in it
- The exhaust is hot and thinner. Here it has normal air density, so the push is a bit too strong close in.
- Ground friction, side wind, the jet's own tail and body in the flow, and anything thrown up by the wind.
- A drone holding its spot doesn't know the wind is coming. A pilot could do better by landing.
- After it hits the fence or the ground, the flight is over. What the video shows after that is drawn.

## Files
- `fly.cpp`: one flight. Drone, motors, battery, jet, gusts, fence, and the link to ArduPilot. `g++ -O2 -std=c++17 fly.cpp -o fly`, then `SITL=path/to/arducopter ./fly 0 w0 500000 300 track.f32`. `./fly wind x 1 1` prints the wind table.
- `batch.py OUT 100 500000 300 250 225 200 175 150 125 100 75 50 25`: all the counted flights.
- `trk.py`, `rep.py`, `look.py`: fly single seeds again with a track, and read a track.
- `data/`: one line per flight for both runs, and the six tracks in the video (`trk/`, 25 numbers a row, 50 rows a second).
