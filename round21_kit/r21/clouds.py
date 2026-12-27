"""Paints cloud maps for sky(clouds=name): python -m r21.clouds [name ...]. Each is tex/clouds_<name>.png, 8192x4096: how sunlit, how thick, glow near the sun"""
import numpy as np, sys, os
import cv2
from scipy.ndimage import map_coordinates as mc, gaussian_filter as gf
from .tex import noise, OUT, ss
#            cover soft  tile m height m wisp seed
PRE=dict(golden=(.55,.80,9000,2600,.10,11),storm=(.90,.75,8000,900,.10,12),fair=(.40,.45,9000,1500,.05,13),high=(.58,1.3,26000,7000,.22,14))
SUN=dict(golden=(-120,9),storm=(-60,35),fair=(-60,45),high=(-120,14))
def make(name,W=8192,sun=None,N=2048):
    cov,soft,S,h,wisp,seed=PRE[name]; H=W//2; n01=lambda a:(a-a.min())/(a.max()-a.min()); rk=lambda a:(np.argsort(np.argsort(a[::4,::4].ravel())).reshape(N//4,N//4)/(N//4)**2).astype(np.float32)
    big=noise(N,2.6,seed=seed); det=noise(N,2.0,lo=8,seed=seed+1); fin=noise(N,1.6,lo=60,seed=seed+2); z=lambda a:(a-a.mean())/a.std(); F=z(big)*.80+z(det)*.36+z(fin)*.05
    wx,wy=z(noise(N,2.8,seed=seed+3)),z(noise(N,2.8,seed=seed+4)); Y,X=np.mgrid[0:N,0:N].astype(np.float32); F=mc(F.astype(np.float32),[(Y+wy*N*wisp*.35)%N,(X+wx*N*wisp)%N],order=1,mode='grid-wrap')
    D=np.clip((F-np.quantile(F,1-cov))/soft/1.6,0,3).astype(np.float32); D=D**1.15; az,el=np.radians(sun or SUN[name]); px=S/N; so=np.zeros_like(D)
    for s,b in ((40,1),(90,2),(180,4),(360,8),(700,14)):
        dx,dy=np.cos(az)*s/px,np.sin(az)*s/px; so+=np.roll(gf(D,b,mode='wrap'),(-int(round(dy)),-int(round(dx))),(0,1))*(.30 if s<200 else .22)
    lit=np.exp(-so*1.15)*.95+.13*np.exp(-so*.25); al=1-np.exp(-D*2.1); thick=np.exp(-gf(D,3,mode='wrap')*.55); lit=lit*(.45+.55*thick)
    lat=(.5-(np.arange(H//2)+.5)/H)*np.pi; lon=((np.arange(W)+.5)/W-.5)*-2*np.pi; ce=np.cos(lat)[:,None]; d=np.stack([ce*np.cos(lon)[None],ce*np.sin(lon)[None],np.broadcast_to(np.sin(lat)[:,None],(H//2,W))],0).astype(np.float32); zz=np.maximum(d[2],.004); R=np.sqrt((6.4e6*zz)**2+2*6.4e6*h)-6.4e6*zz; u=(d[1]*R/px)%N; v=(d[0]*R/px)%N; cp=np.array([u,v],np.float32); smp=lambda a:mc(a,cp,order=1,mode='grid-wrap')
    lo=np.clip((np.log2(np.maximum(R*np.pi/H/zz/px,1e-3))-.5),0,4)     # far away clouds are averaged, or they turn into sparkle
    A=0;L=0;w0=0
    for lv in range(5):
        w=np.clip(1-abs(lo-lv),0,1); 
        if w.max()<=0: continue
        a=gf(al,2.**lv*.6,mode='wrap') if lv else al; l=gf(lit*al,2.**lv*.6,mode='wrap')/(a+1e-3) if lv else lit; A=A+w*smp(a); L=L+w*smp(l)
    cs=np.clip((d*np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)],np.float32)[:,None,None]).sum(0),0,1); G=(cs**30*.9+cs**300*1.2)*(1-A)*A*2; hz=ss(.0,.09,d[2]); A=A*(.10+.90*hz) if name!='storm' else np.maximum(A,.35)
    im=np.zeros((H,W,3),np.float32); im[:H//2]=np.stack([G,A,L],-1); im[H//2:]=(0,.8,.3) if name=='storm' else 0; f=f'{OUT}/clouds_{name}.png'; cv2.imwrite(f[:-4]+'_part.png',(np.clip(im/[1,1,1.25],0,1)*65535).astype(np.uint16)); os.replace(f[:-4]+'_part.png',f); print(name,A.mean(),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or PRE: make(n)
