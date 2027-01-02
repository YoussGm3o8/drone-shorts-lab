"""a cover for each version, out of the finished pictures: python cover.py A 1.0   (seconds into its opening). Needs the pictures kept, KEEP=1 with batch.py"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); sys.argv=sys.argv[:1]
import dropbet as G; from PIL import Image; from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; i=int(round((F.start('o'+v)+t)*30)); im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':('Motors *OFF*\nWho lands first?',112),'B':('Hovering vs\n*77 km/h*',124),'C':('I turn *BOTH*\ndrones off',124),'D':('Which landed\n*FIRST?*',132),'E':("Your teacher\nsays it's a *TIE*",112)}[v]
post.put(im,post._card((W[0],None,W[1],post.YEL)),540,dict(C=330,E=315).get(v,380),1.,1.); o=f'{F.out}/dropbet_{v}_cover.jpg'; Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(o,quality=95); print(o)
