#!/bin/bash
# ./amrun.sh flights/fly_mars.py mars : an ArduMorph flight. Needs an ArduMorph clone with its own venv (AMPY) and ArduPilot built for SITL
cd "$(dirname "$0")"; . ./env.sh; export ARDUMORPH=${ARDUMORPH:?path of the ArduMorph clone} PYTHONPATH=$ARDUMORPH:$PWD/flights ARDUMORPH_SITL_BIN=${BIN:-$ARDUPILOT_DIR/build/sitl/bin/arducopter}; exec ${AMPY:-python3} -u "$@"
