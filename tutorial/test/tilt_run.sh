#!/bin/bash
# usage: tilt_run.sh <logname> <seconds>
TUT=$(cd "$(dirname "$0")/.." && pwd); mkdir -p /tmp/run_tilt && cd /tmp/run_tilt
pkill -f 'arduplane --model JSON' ; pkill -f 'tiltrotor_runway.sdf'; sleep 2
rm -f eeprom.bin; source $TUT/test/env.sh
D=/home/pilot/ardupilot/Tools/autotest/default_params
setsid gz sim -s -r -v2 $TUT/worlds/tiltrotor_runway.sdf > gz.log 2>&1 < /dev/null &
sleep 8
setsid /home/pilot/ardupilot/build/sitl/bin/arduplane --model JSON --defaults $D/quadplane.parm,$TUT/params/tiltrotor.parm${EXTRA:+,$EXTRA} -I0 > ap.log 2>&1 < /dev/null &
sleep 3
timeout $(( $2 + 90 )) /home/pilot/venv-ardupilot/bin/python -u $TUT/test/fly_tilt.py $2 ${IV:-3} > /tmp/$1.log 2>&1
grep -v '^ST $' /tmp/$1.log | grep -v PreArm | tail -60
