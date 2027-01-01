cd "$(dirname "$0")"; mkdir -p out
i=0; for sp in arm rope top under; do for sd in 0 1 2 3 4 5; do echo "$sp$sd $sp $sd"; done; done > jobs
worker(){ w=$1; awk "NR%4==$w" jobs | while read t sp sd; do timeout 150 python fly.py $t $w $sp $sd > out/$t.txt 2>&1 </dev/null; done; }
for w in 0 1 2 3; do worker $w & done; wait; echo ALLDONE > out/done
