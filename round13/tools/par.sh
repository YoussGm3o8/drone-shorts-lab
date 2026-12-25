#!/bin/bash
# tools/par.sh 'cmd1' 'cmd2' ... : flights side by side, each on its own simulator number
. ./env.sh; i=${I0:-10}; for c in "$@"; do i=$((i+1)); (cd flights; INST=$i timeout ${TMO:-100} $PY $c > ../out/par_$i.log 2>&1; tail -${TL:-3} ../out/par_$i.log | cut -c1-200) & sleep .4; done; wait
