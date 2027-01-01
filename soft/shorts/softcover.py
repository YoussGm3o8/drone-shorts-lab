"""a cover for each version: python softcover.py A 1.2 [y]   draws one clean frame with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); y=float(sys.argv[3]) if len(sys.argv)>3 else None; sys.argv=sys.argv[:1]
import soft as G; from PIL import Image; from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; F.out=F.out+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round(t*30))
if not os.path.exists(F.path(i)): F.draw(i,F.path(i),1.,40,3)
im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'What if the\narms get\n*SOFTER?*','B':'*NOODLE*\narms','C':'Arms made of\n*POOL NOODLE*','D':'Stiff to\n*NOODLE*','E':'Would you\n*FLY* this?'}
Y=dict(A=430,B=400,C=400,D=400,E=400); post.put(im,post._card((W[v],None,112 if v in 'AC' else 150,post.YEL)),540,y or Y[v],1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'out/soft_{v}_cover.jpg',quality=95)
