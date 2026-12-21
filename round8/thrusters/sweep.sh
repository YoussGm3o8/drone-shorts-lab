#!/bin/bash
# gain sweep, 4 SITL instances at a time. usage: bash thrusters/sweep.sh
cd "$(dirname "$0")/.."
run() { TAG=$1 INST=$2 KP=$3 KD=$4 KI=$5 TAU=${7:-1.0} SPEEDUP=8 python3 thrusters/fly_wind.py $6 > /tmp/sw_$1.log 2>&1; }
i=0
for kp in 0.9 1.6 2.5 4.0; do
  kd=$(python3 -c "print(round(1.6*$kp**0.5,2))"); ki=$(python3 -c "print(round(0.15*$kp,3))")
  run t_$kp $((i%4)) $kp $kd $ki tilt & i=$((i+1))
done; wait
for kp in 1.6 2.5 4.0 6.0; do
  kd=$(python3 -c "print(round(1.6*$kp**0.5,2))"); ki=$(python3 -c "print(round(0.15*$kp,3))")
  run s_$kp $((i%4)) $kp $kd $ki split 1.0 & i=$((i+1))
done; wait
