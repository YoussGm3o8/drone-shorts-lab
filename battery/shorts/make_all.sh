#!/bin/bash
# draws everything: the shared part once inside version A, then the other four openings. Can be stopped and started again.   bash make_all.sh [folder for finished parts]
cd "$(dirname "$0")"; . ./env.sh; P=${1:-out/parts}; mkdir -p $P
SH="row race1 five race2 bet race3 last why"
get(){ # version shot: use a finished part when there is one
  local o=out/battery_$1/parts; mkdir -p $o; for n in ${@:2}; do f=$(VER=$1 $PY -c "import sys; sys.argv=['x']; import battery as b; print(b.F.part('$n'))" 2>/dev/null | tail -1); [ -f "$f" ] || { [ -f $P/$n.mkv ] && cp $P/$n.mkv "$f"; }; [ -f "$f" ] || { VER=$1 $PY battery.py make $n --keep >> make_$1.log 2>&1; [ -f "$f" ] && cp "$f" $P/.$n.tmp && mv $P/.$n.tmp $P/$n.mkv; }; done; }
get A openA $SH; get B openB; get C openC; get D openD; get E openE openE2
for v in B C D E; do get $v $SH; done; echo ALLDONE
