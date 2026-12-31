"""VER=A python cover.py <frame> <out.jpg> <text with *key*> [text size]"""
import sys,os,numpy as np,battery as G
from PIL import Image
from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; im=np.asarray(post.frame(F,int(sys.argv[1]))).astype(np.float32)/255
post.put(im,post._card((sys.argv[3].replace('\\n','\n'),None,int(sys.argv[4]) if len(sys.argv)>4 else 130,post.YEL)),540,395,1.,1.)
Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(sys.argv[2],quality=95)
