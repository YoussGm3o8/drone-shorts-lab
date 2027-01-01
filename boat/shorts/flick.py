"""same measure as 'boatfilm.py flicker', on the finished parts: three places in every shot. usage: flick.py part.mkv ..."""
import sys,subprocess as sp; sys.path.insert(0,'.')
import numpy as np
from r21 import steady
for p in sys.argv[1:]:
    b=sp.run(['ffmpeg','-v','error','-i',p,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True).stdout; A=np.frombuffer(b,np.uint8).reshape(-1,1920,1080,3); n=len(A); r=[]
    for a in sorted({0,max(0,n//2-3),max(0,n-7)}): s=steady.shake(list(A[a:a+6])); r.append(f'{a/30:.1f}s {np.nanmedian(s):.2f} / {np.nanpercentile(s,90):.2f}')
    print(p.split('/')[-1],n,'frames  ','   '.join(r),flush=True)
