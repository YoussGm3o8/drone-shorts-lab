#!/bin/bash
# Fly everything again and export the tracks. The exports are already in data/, so you only need this to change a flight.
# Needs ArduPilot 4.7 SITL (ARDUPILOT_DIR) and, for 1, 3, 4 and 7, ArduMorph next to this repo (or set ARDUMORPH and ARDUMORPH_SITL_BIN).
set -e; cd "$(dirname "$0")"; mkdir -p runs data; X="python tools/export.py"; F="python flights"
# 1 wing at 45 degrees (writes data/wing45.json itself)
$F/fly_wing45.py
# 2 32 motors: tag, random seed or "corner", seconds between kills, SITL instance, how many to kill
$F/fly_m32.py m32a 1 1.2 0 16 | tee runs/m32a.txt; python tools/m32_export.py m32a m32a 40 99
$F/fly_m32.py m32c corner 1 1 | tee runs/m32c.txt; python tools/m32_export.py m32c m32c 50 70
# 3 tandem biplane: balanced, balance point 18 mm off (battery 61 mm), and the hover that ArduMorph reads
$F/fly_tandem.py tandem 0; $F/fly_tandem.py tandem_off 18; HOVER=1 $F/fly_tandem.py tandem_hov 18
# 4 tandem helicopter
$F/fly_theli.py
# 5 plane follow: five planes at once
$F/fly_follow.py 5; for k in 1 2 3 4 5; do $X foll$k 60 --ch RCOU.C1=ail RCOU.C2=ele RCOU.C3=thr RCOU.C4=rud; done
# 6 acro in a box (SEED and BOX=0 change the flight)
$F/fly_acro.py acro2; $X acro2 55 130 --ch RCOU.C1=m1 RCOU.C2=m2 RCOU.C3=m3 RCOU.C4=m4
# 7 the designed plane. flights/design60.toml is what this printed: ardumorph design --plane --flight-min 60 --payload-kg 0.5
$F/fly_design.py
# 8 coffee: release height in metres
C="--ch RCOU.C5=m5 RCOU.C6=m6 RCOU.C7=m7 RCOU.C8=m8 RCOU.C3=thr RCOU.C10=grip RCOU.C1=ail RCOU.C2=ele RCOU.C4=rud"
for h in 10 1.5 0; do $F/fly_place.py $h; done; $X place10 20 120 $C; $X place1.5 20 130 $C; $X place0 20 $C
# 9 flower: tag, script on
$F/fly_spiro.py spiro1 1; $X spiro1 60
# 10 light show: drones a to b, PAR at a time
$F/fly_show.py 0 100; python tools/show_export.py
