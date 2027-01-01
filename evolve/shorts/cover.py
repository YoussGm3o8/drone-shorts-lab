"""covers: python cover.py <version> <shot> <frame in the shot> <y> <size> <words with \\n and *key*> out.jpg"""
import sys,numpy as np; v,shot,k,y,s,txt,out=sys.argv[1:8]; sys.argv=sys.argv[:1]
import os; sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import evo as G
from PIL import Image
from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; a,b=F.reach(shot); im=np.asarray(post.frame(F,a+int(k))).astype(np.float32)/255
post.put(im,post._card((txt.replace('\\n','\n'),None,int(s),post.YEL)),540,int(y),1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(out,quality=95)
