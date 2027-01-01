"""frames in a row as they'll look: python seq.py FRAME N STEP out.jpg [x0,y0,x1,y1]"""
import sys,numpy as np; a,n,st,out=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),sys.argv[4]; box=[int(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else None; sys.argv=sys.argv[:1]
import jb as G; from PIL import Image; from r21 import post
ims=[Image.fromarray(np.asarray(post.frame(G.F,a+i*st))) for i in range(n)]
ims=[im.crop(box) if box else im.resize((360,640),Image.LANCZOS) for im in ims]; w,h=ims[0].size; s=Image.new('RGB',(w*n,h)); [s.paste(im,(i*w,0)) for i,im in enumerate(ims)]; s.save(out,quality=92); print(s.size)
