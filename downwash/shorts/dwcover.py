"""a cover for each version: python dwcover.py A 0.93 [y]   draws one clean frame with the cover's own words"""
import sys,os,numpy as np
v,t=sys.argv[1],float(sys.argv[2]); y=float(sys.argv[3]) if len(sys.argv)>3 else None; sys.argv=sys.argv[:1]
import dw as G; from PIL import Image; from r21 import post
F=G.F; O=F.out; F.ov.draw=lambda im,t:None; F.out=O+'/cover_'+v; os.makedirs(F.out+'/frames',exist_ok=True); i=int(round((F.start('o'+v)+t)*30))
if not os.path.exists(F.path(i)): F.draw(i,F.path(i),1.,32,3)
im=np.asarray(post.frame(F,i)).astype(np.float32)/255
W={'A':'Which one is\nin *TROUBLE?*','B':'*FULL POWER,*\nstill *DOWN*','C':'*370x*\nHEAVIER','D':'*TOP* or\n*BOTTOM?*','E':'What did\n*THIS?*'}; Y=dict(A=745,B=420,C=1280,D=745,E=440)
post.put(im,post._card((W[v],None,124 if v in 'AB' else 150,post.YEL)),540,y or Y[v],1.,1.); Image.fromarray((im.clip(0,1)*255).astype('uint8')).save(f'{O}/downwash_{v}_cover.jpg',quality=95); print('ok',v,i)
