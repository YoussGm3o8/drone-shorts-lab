#!/bin/bash
# params_run.sh <logname> NAME=VAL ...   (DASH=150 DASHT=30 for the long dash)
# Needs Xvfb on :7 when there is no screen: Xvfb :7 -screen 0 1280x720x24 &
D=$(cd "$(dirname "$0")" && pwd); source "$D/env.sh"; ARDU=${ARDU:-$HOME/ardupilot}
LOG=$1; shift
pkill -f arducopter; pkill -f "gz sim -s"; sleep 2; pkill -9 -f "gz sim -s"; pkill -9 -f arducopter
rm -rf /tmp/run_p && mkdir -p /tmp/run_p && cd /tmp/run_p
DISPLAY=:7 setsid gz sim -s -r -v2 iris_runway.sdf > gz.log 2>&1 < /dev/null &
sleep 15
P=$ARDU/Tools/autotest/default_params
setsid $ARDU/build/sitl/bin/arducopter --model JSON --defaults $P/copter.parm,$P/gazebo-iris.parm -I0 > sitl.log 2>&1 < /dev/null &
sleep 3
timeout 150 ${PY:-python3} -u "$D/fly_params.py" "$@" > /tmp/$LOG.log 2>&1
cat /tmp/$LOG.log | grep -v "^ST PreArm"
