"""a cover for each version: python grabcover.py A 1.2 [y]   draws one clean frame with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); y=float(sys.argv[3]) if len(sys.argv)>3 else None; sys.argv=sys.argv[:1]
import grab as G; from PIL import Image; from r21 import post
F=G.F; F.ov.draw=lambda im,t:None; F.out=F.out+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round(t*30))
if not os.path.exists(F.path(i)): F.draw(i,F.path(i),1.,40,3)
im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'Why does it\nfight back\n*HARDER?*','B':'It just\n*LET GO*','C':'Same tilt,\n*HARDER* push','D':'*BEAR* vs\n*DRONE*','E':'It has\n*NO IDEA*'}
Y=dict(A=430,B=400,C=400,D=400,E=400); post.put(im,post._card((W[v],None,118 if v in 'AC' else 140,post.YEL)),540,y or Y[v],1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'out/grab_{v}_cover.jpg',quality=95)
