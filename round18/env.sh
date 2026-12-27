# . ./env.sh before any render or flight. PY is the python with numpy, scipy, soundfile, pymavlink
export PY=${PY:-python3} ARDUPILOT_DIR=${ARDUPILOT_DIR:-$HOME/ardupilot}
export WII_CHROME=${WII_CHROME:-$(ls -d "$(dirname "${BASH_SOURCE[0]}")"/chrome/*/*/*/chrome-headless-shell 2>/dev/null | head -1)}
unset DISPLAY
