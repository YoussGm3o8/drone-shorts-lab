. ~/venv/bin/activate; w=$1; n=$2; i=0; mkdir -p logs
while read -r t r; do i=$((i+1)); [ $((i%n)) = $w ] || continue; grep -q "\"tag\": \"$t\"" results.jsonl 2>/dev/null || timeout 240 python fly_bet.py $t $w $r > logs/$t.txt 2>&1; done < queue.txt
