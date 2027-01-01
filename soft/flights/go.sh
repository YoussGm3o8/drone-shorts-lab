# bash go.sh <first instance> "tag soft seed NAME=v" ...   starts them side by side, waits at most ~55 s
. ~/venv/bin/activate; export ARDUPILOT_DIR=~/ardupilot; i=$1; shift; L=""
for x in "$@"; do set -- $x; t=$1; shift; (setsid nohup timeout 240 python fly_soft.py $t $i "$@" > logs/$t.txt 2>&1 &); i=$((i+1)); L="$L $t"; done
for k in $(seq 11); do sleep 5; n=0; for t in $L; do grep -qE "RESULT|Error" logs/$t.txt && n=$((n+1)); done; [ $n = $(echo $L|wc -w) ] && break; done
bash show.sh $L
