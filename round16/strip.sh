#!/bin/bash
# ./strip.sh short step : every step-th frame on one sheet, out/<short>_strip.jpg (step 70 takes about a minute). Do this before a full render
cd "$(dirname "$0")"; . ./env.sh; mkdir -p out; T=$(mktemp -d out/$1_e.XXXX); node engine/render.mjs shorts/$1.js $T --workers 1 --every ${2:-70} --force >/dev/null; $PY - $1 $T <<'P'
import sys,glob; from PIL import Image
f=sorted(glob.glob(f'{sys.argv[2]}/*.jpg')); c=9; r=-(-len(f)//c); im=Image.new('RGB',(c*216,r*384))
for i,x in enumerate(f): im.paste(Image.open(x).resize((216,384)),(i%c*216,i//c*384))
im.save(f'out/{sys.argv[1]}_strip.jpg'); print(len(f),'frames')
P
