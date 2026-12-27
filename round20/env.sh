# . ./env.sh before any render or flight. PY is the python with numpy, scipy, soundfile, pymavlink
export PY=${PY:-python3} ARDUPILOT_DIR=${ARDUPILOT_DIR:-$HOME/ardupilot}
export WII_CHROME=${WII_CHROME:-$(find -L "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/chrome" -type f -name chrome-headless-shell | head -1)}
unset DISPLAY
