#!/bin/bash
# ./pv.sh short still,still : the named stills side by side in out/<short>_pv.jpg
cd "$(dirname "$0")"; . ./env.sh; node engine/render.mjs shorts/$1.js out/$1_t --still $2 --force > out/$1_pv.log 2>&1 || tail -5 out/$1_pv.log; $PY - $1 $2 <<'P'
import sys; from PIL import Image
n=sys.argv[2].split(','); im=Image.new('RGB',(len(n)*486,864))
for i,x in enumerate(n): im.paste(Image.open(f'out/{sys.argv[1]}_t/{x}.jpg').resize((486,864)),(i*486,0))
im.save(f'out/{sys.argv[1]}_pv.jpg')
P
