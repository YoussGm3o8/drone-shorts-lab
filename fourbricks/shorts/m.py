import sys,subprocess,os
from PIL import Image
ts=[float(x) for x in sys.argv[1].split(',')]; k=sys.argv[3] if len(sys.argv)>3 else '.4'
r=subprocess.run([os.environ['PY'],'fb.py','still',sys.argv[1],'--k',k],capture_output=True,text=True)
if r.returncode: print(r.stderr[-1800:]); sys.exit(1)
im=[Image.open(f'out/fb/still_{t:05.2f}.jpg').resize((405,720)) for t in ts]; c=min(6,len(im)); W=Image.new('RGB',(405*c,720*((len(im)+c-1)//c)))
[W.paste(x,(405*(i%c),720*(i//c))) for i,x in enumerate(im)]; W.save(sys.argv[2],quality=90)
