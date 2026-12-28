"""Pictures for the space drop, all worked out here: farmland from high up, farmland from lower down with the runway, broken cloud. They repeat, so the ground can go on to the horizon."""
import numpy as np,cv2,os
def noise(n,beta,lo,seed,hi=1e9):
    r=np.random.default_rng(seed); f=np.fft.rfft2(r.normal(size=(n,n)).astype(np.float32)); k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.rfftfreq(n)[None]*n); a=np.where((k>=lo)&(k<hi),np.maximum(k,1)**-beta,0); x=np.fft.irfft2(f*a,s=(n,n)); return ((x-x.mean())/x.std()).astype(np.float32)
sm=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
def land(n,cells,seed,lakes=1.55,forest=.35,road=.03,px=1.,warp=6):
    r=np.random.default_rng(seed); Y,X=np.mgrid[0:n,0:n].astype(np.float32); w1,w2,big,med,fin=noise(n,2.2,2,seed+1),noise(n,2.2,2,seed+2),noise(n,1.9,2,seed+3),noise(n,1.5,8,seed+4),noise(n,.8,60,seed+5)
    U=((X+w1*warp)/n*cells)%cells; Vv=((Y+w2*warp)/n*cells)%cells; i=U.astype(int)%cells; j=Vv.astype(int)%cells; k=r.integers(0,4,(cells,cells)); fu,fv=U%1,Vv%1; sub=np.where(k[j,i]==1,(fu*2).astype(int),np.where(k[j,i]==2,(fv*2).astype(int),np.where(k[j,i]==3,(fu*3).astype(int),0))); h=r.random((cells,cells,3))[j,i,sub]; h2=r.random((cells,cells,3))[j,i,sub]
    P=np.array([(.075,.125,.028),(.12,.17,.035),(.26,.235,.075),(.33,.27,.12),(.17,.115,.06),(.095,.15,.05),(.21,.22,.06),(.40,.33,.13)],np.float32); c=P[(h*8).astype(int)%8]*(.8+.4*h2[...,None]); e=np.minimum(np.minimum(fu,1-fu),np.minimum(fv,1-fv)); 
    st=np.where((h2>.5),fu,fv); c*=1+.07*np.sin(st*6.283*14)[...,None]
    c=np.where((e<road)[...,None],np.array((.10,.11,.06),np.float32)*1.1,c); f=sm(big*.75+med*.45,forest,forest+.10)[...,None]; tr=np.array((.022,.050,.014),np.float32)*(1+.35*np.clip(fin,-2,2))[...,None]; c=c*(1-f)+tr*f
    hill=noise(n,2.1,3,seed+7); gx=np.roll(hill,-1,1)-np.roll(hill,1,1); c*=np.clip(1+gx/gx.std()*.10,.6,1.5)[...,None]
    riv=np.abs(noise(n,2.4,2,seed+8,40)+.15*w1); q=np.hypot(np.roll(riv,1,0)-riv,np.roll(riv,1,1)-riv)+1e-6; wat=np.maximum(sm(-riv,-.018,-.010),sm(noise(n,1.9,5,seed+9),lakes,lakes+.03))[...,None]; c=c*(1-wat)+np.array((.018,.055,.085),np.float32)*wat
    c*=(1+.10*np.clip(fin,-2,2))[...,None]; return np.clip(c,0,1)
def clouds(n,seed,cover=.35):
    a=noise(n,1.55,4,seed); b=noise(n,2.0,2,seed+1,14); m=a*.75+b*.85; d=np.clip((m-cover)/1.6,0,None); al=1-np.exp(-d*5.5); hgt=cv2.GaussianBlur(np.sqrt(d),(0,0),1.2); s=np.roll(hgt,-3,1)-np.roll(hgt,3,1); sh=np.clip(.80+s/ (s.std()+1e-6)*.13-.10*np.clip(d-.8,0,1),.42,1.08); return al,sh
def save(f,c,al=None):
    s=np.clip(c,0,1)**(1/2.2); o=(s[...,::-1]*255+.5).astype(np.uint8)
    if al is not None: o=np.dstack([o,(np.clip(al,0,1)*255+.5).astype(np.uint8)])
    cv2.imwrite(f,o)
def make(D):
    os.makedirs(D,exist_ok=True); n=4096
    c=land(n,200,11,warp=22); al,sh=clouds(n,31,.45); s=np.roll(np.roll(al,14,1),4,0); c*=1-.55*s[...,None]; save(D+'/land_hi.png',c); save(D+'/cloud_hi.png',np.repeat((sh**2.2*.98)[...,None],3,2),al)
    c=land(n,26,52,lakes=1.9,forest=.55,road=.012,warp=26); save(D+'/land_lo.png',c)
if __name__=='__main__':
    import sys; make(sys.argv[1]); [cv2.imwrite(f'/tmp/{x}.jpg',cv2.imread(f'{sys.argv[1]}/{x}.png')[:1400,:1400]) for x in ('land_hi','cloud_hi','land_lo')]
    cv2.imwrite('/tmp/all.jpg',cv2.resize(np.hstack([cv2.imread(f'/tmp/{x}.jpg') for x in ('land_hi','cloud_hi','land_lo')]),None,fx=.45,fy=.45,interpolation=cv2.INTER_AREA))
