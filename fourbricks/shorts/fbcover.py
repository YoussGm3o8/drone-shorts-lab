"""a cover for each version: python fbcover.py A 1.2 [y]   time is on the full timeline (B 4.0 1070, C 6.5 350, D 8.9, E 12.9)   draws one clean frame with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); y=float(sys.argv[3]) if len(sys.argv)>3 else None; sys.argv=sys.argv[:1]
import fb as G; from PIL import Image; from r21 import post
F=G.F; d0=F.ov.draw
F.out=F.out+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round(t*30)); F.ov.T.clear(); F.ov.draw=d0 if v=='D' else lambda im,t:None
if not os.path.exists(F.path(i)): F.draw(i,F.path(i),1.,40,3)
im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'Which one\n*CRASHES?*','B':'Where is it\n*WORST?*','C':'*PICK* one','D':'Which brick\n*DID THIS?*','E':'Does it\n*CRASH?*'}
Y=dict(A=420,B=430,C=430,D=430,E=430); post.put(im,post._card((W[v],None,140,post.YEL)),540,y or Y[v],1.,1.); os.makedirs('out',exist_ok=True); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'out/fourbricks_{v}_cover.jpg',quality=95)
