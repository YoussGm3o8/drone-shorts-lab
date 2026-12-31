"""a cover for each version: python flipcover.py A 0.93 [more samples]   draws one clean frame with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); sys.argv=sys.argv[:1]
import flip as G; from PIL import Image; from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; F.out=F.out+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round(t*30)); F.draw(i,F.path(i),1.,40,3); im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'One propeller\n*UPSIDE DOWN*','B':'One *WRONG*\npropeller','C':'36 km/h with\n1 propeller\n*UPSIDE DOWN*','D':'Will it\n*FLY?*','E':'Spot the\n*MISTAKE*'}
Y=dict(A=372,B=820,C=440,D=372,E=400); post.put(im,post._card((W[v],None,120 if v in 'AC' else 140,post.YEL)),540,Y[v],1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'out/flipprop_{v}_cover.jpg',quality=95)
