#!/bin/bash
# ./tools/chk.sh short: format, loudness and a sheet of frames from the finished mp4
f=out/$1.mp4; ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate -show_entries format=duration,size -of csv=p=0 $f; ffmpeg -hide_banner -i $f -af ebur128=peak=true -vn -f null - 2>&1 | grep -E "^\s+(I|Peak|LRA):" | tail -3; d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $f); ffmpeg -y -v error -i $f -vf "fps=14/$d,scale=270:-1,tile=7x2" -frames:v 1 out/$1_chk.jpg
