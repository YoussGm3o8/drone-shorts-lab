"""all the runs of round 17 -> data/*.json"""
import sys; sys.path.insert(0,'lib'); from p17 import *
C=('as','beltx','thr','ail','ele','rud','wheel','belt','T','g','cut','x','lift','pw3','el','er')
def info(n):
    D=load(n); T=D['t']; i0=np.argmax(D['T']>3); dd=np.argmax(D['dead']>0); print(n,'t %.1f..%.1f  thrust on %.2f  dead %.2f  held off %.2f'%(T[0],T[-1],T[i0],T[dd] if D['dead'].any() else -1,T[np.argmax(D['held']<1)])); return D,T[i0],T[dd]
L=dict(b0=(-6,12),b45=(-6,12),bbr=(-6,14)); 
for n,(a,b) in L.items(): D,t,_=info(n); export(n,n,t+a,t+b,C)
info('car'); export('car','car',22,39,C)
for n in ('sa','sb'): D,t,d=info(n); export(n,n,D['t'][0]+14 if 0 else max(D['t'][0],(D['t'][np.argmax(D['cut']<.99)])-6),D['t'][-1],C)
for n in ('d0','k5'): D,t,d=info(n); i=np.argmax(D['n']>420); print('  door at %.2f'%D['t'][i]); export(n,n,D['t'][i]-14,D['t'][i]+9,C,dt=.01)
for n in ('p1','p2','p3','p8'): D,t,d=info(n); r=D['t'][np.argmax(D['held']<1)] if (D['held']>0).any() else D['t'][0]; print('  release',r); export(n,n,r-1,D['t'][-1],C)
D,t,d=info('r1'); export('r1','r1',D['t'][0],D['t'][-1],C)
