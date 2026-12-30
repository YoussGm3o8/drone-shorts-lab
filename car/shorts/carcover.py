import sys,numpy as np,car as G
from PIL import Image
from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; i=int(sys.argv[1]); im=np.asarray(post.frame(F,i)).astype(np.float32)/255
for txt,y,s in (('Hover in a\nmoving *CAR?*',395,132),): post.put(im,post._card((txt,None,s,post.YEL)),540,y,1.,1.)
Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(sys.argv[2],quality=95)
