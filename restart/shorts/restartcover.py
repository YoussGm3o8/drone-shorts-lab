"""a cover for each version: python restartcover.py A 0.93   draws one clean frame of the film with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); sys.argv=sys.argv[:1]
import restart as G; from PIL import Image; from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; F.out=F.out+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round(t*30)); F.draw(i,F.path(i),1.,40,3); im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'Motors *OFF*\nat 85 m','B':'*0.1 s*\ntoo late','C':'How *LATE*\ncan it wake up?','D':'Off and\non *AGAIN?*','E':'Saved by\n*13 cm*'}
Y=dict(A=400,B=372,C=400,D=372,E=372); post.put(im,post._card((W[v],None,120 if v in 'C' else 140,post.YEL)),540,Y[v],1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'out/restart_{v}_cover.jpg',quality=95)
