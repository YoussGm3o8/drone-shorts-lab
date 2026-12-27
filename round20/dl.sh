#!/bin/bash
# DEST=/mnt/project-files/shorts/round12 ./dl.sh short name : copy the checked short and thumbnail, compare the copies
cd "$(dirname "$0")"; D=${DEST:?set DEST}; mkdir -p $D; cp out/$1.mp4 $D/$2.mp4; cp out/${1}_s/thumb.jpg $D/$2_thumb.jpg; cmp out/$1.mp4 $D/$2.mp4 && cmp out/${1}_s/thumb.jpg $D/$2_thumb.jpg && ls -la $D/$2*
