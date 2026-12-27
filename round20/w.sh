#!/bin/bash
# ./w.sh [seconds]: wait for the next RENDERED or that many seconds, then print progress
cd "$(dirname "$0")"; c() { grep -l RENDERED out/*.log 2>/dev/null | wc -l; }; a=$(c); for ((i=0;i<${1:-100};i+=5)); do sleep 5; [ $(c) != $a ] && break; done
date -u +%H:%MZ; for f in out/*.log; do echo "$f $(tail -c 200 $f | tail -1)"; done; echo queue: $(cat queue.txt)
