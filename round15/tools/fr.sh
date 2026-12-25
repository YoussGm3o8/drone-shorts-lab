#!/bin/bash
# ./tools/fr.sh short n0 n1 ... : ten finished frames on one sheet, out/chk/<short>.jpg
cd "$(dirname "$0")/.."; mkdir -p out/chk; ${PY:-python3} - "$@" <<'P'
import sys; from PIL import Image
n=sys.argv[1]; F=[int(x) for x in sys.argv[2:]]; o=Image.new('RGB',(2430,864*((len(F)+4)//5)))
for i,f in enumerate(F): o.paste(Image.open(f'out/{n}/{f:05d}.jpg').resize((486,864),Image.LANCZOS),((i%5)*486,(i//5)*864))
o.save(f'out/chk/{n}.jpg',quality=88)
P
