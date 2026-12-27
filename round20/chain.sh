#!/bin/bash
# ./chain.sh after name workers: once <after> says RENDERED, render <name>, keeping frames already on disk; two more goes if the browser dies
cd "$(dirname "$0")"; until grep -q RENDERED out/$1.log; do sleep 3; done
for k in 1 2 3; do ./rn.sh $2 $3 --resume > out/$2.log 2>&1; grep -q RENDERED out/$2.log && break; sleep 5; done
