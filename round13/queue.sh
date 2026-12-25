#!/bin/bash
# W=3 ./queue.sh : renders the names in queue.txt one after the other. Add names while it runs, a STOP line ends it. Start two (W=3 and W=2) on 4 cores
cd "$(dirname "$0")"; mkdir -p out; touch queue.txt; while true; do
  n=$(flock queue.lock sh -c 'head -n1 queue.txt; [ "$(head -n1 queue.txt)" = STOP ] || sed -i 1d queue.txt'); [ "$n" = STOP ] && exit; if [ -z "$n" ]; then sleep 5; continue; fi
  ./rn.sh $n ${W:-3} > out/$n.log 2>&1; done
