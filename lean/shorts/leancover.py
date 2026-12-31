"""cover for a version: a still of a moment with the words of its opening. V=A $PY leancover.py <seconds> <out.jpg> "words" [y] [size]"""
import sys,numpy as np,cv2
src,out,txt=sys.argv[1],sys.argv[2],sys.argv[3].replace('|','\n'); y=int(sys.argv[4]) if len(sys.argv)>4 else 420; z=int(sys.argv[5]) if len(sys.argv)>5 else 132; sys.argv=sys.argv[:1]
from r21 import post
from PIL import Image
im=np.asarray(Image.open(src).convert('RGB')).astype(np.float32)/255
post.put(im,post._card((txt,None,z,post.YEL)),540,y,1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(out,quality=94)
