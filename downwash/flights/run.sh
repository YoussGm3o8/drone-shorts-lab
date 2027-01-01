# run.sh case:inst ...  all at once
for x in "$@"; do n=${x%%:*}; i=${x##*:}; J=$(python3 -c "import json;print(json.dumps(json.load(open('cases.json'))['$n']))"); timeout 280 python3 fly.py $n $i "$J" > $n.log 2>&1 & done; wait; for x in "$@"; do n=${x%%:*}; grep -A9 "^==\|Error" $n.log; done
