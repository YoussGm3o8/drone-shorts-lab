"""python cover.py <shot> <frame in the shot> <percent or -> <metres> out.jpg : one frame of the video as the cover, same number, same words"""
import sys,numpy as np; shot,k,pc,d,out=sys.argv[1:6]; txt=sys.argv[6] if len(sys.argv)>6 else ''; sys.argv=sys.argv[:1]
import jb as G
from PIL import Image
from r21 import post
F=G.F; h=F.ov; h.draw=lambda im,t:h.hot(im,int(t*F.fps)); a,b=F.reach(shot); im=np.asarray(post.frame(F,a+int(k))).astype(np.float32)/255
if pc!='-': h.top(im,float(pc),float(d),k=1.08,y=40)
if txt: post.put(im,post._card((txt,None,112,post.YEL)),540,1345,1.,1.)
Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(out,quality=95)
