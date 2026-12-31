"""my own version of the kit's beat check with numpy only: is the beat there all along, any silence, any jump"""
import sys,numpy as np
from scipy.signal import resample_poly
def go(x,sr,name,bpm=None):
    x=x.mean(1) if x.ndim>1 else x; x=resample_poly(x,16000,sr); h=256; n=2048; F=np.lib.stride_tricks.sliding_window_view(np.pad(x,(n//2,n//2)),n)[::h]*np.hanning(n); S=np.abs(np.fft.rfft(F,axis=1)); fps=16000/h
    e=np.geomspace(40,7800,41); f=np.fft.rfftfreq(n,1/16000); M=np.stack([S[:,(f>=a)&(f<max(b,a+9))].mean(1) for a,b in zip(e,e[1:])],1); L=20*np.log10(M/M.max()+1e-4); o=np.maximum(0,np.diff(L,axis=0,prepend=L[:1])).mean(1)
    r=20*np.log10(np.sqrt((F**2).mean(1))+1e-6); sil=(r<np.median(r)-20).sum()/fps; w=int(3*fps); P=[]
    lags=np.arange(int(fps*60/190),int(fps*60/70)); G=[]
    for i in range(len(o)):
        q=o[max(0,i-w//2):i+w//2]; q=q-q.mean(); d=(q*q).sum()+1e-9; G.append([ (q[l:]*q[:-l]).sum()/d*len(q)/(len(q)-l) for l in lags])
    G=np.array(G); k=G.mean(0).argmax(); p=G[:,max(0,k-1):k+2].max(1); print(f'{name}: pulse at {60*fps/lags[k]:.0f} bpm, mean {p.mean():.2f}, weakest {p.min():.2f}, lost {(p<.18).sum()/fps:.1f} s, silent {sil:.1f} s')
for a in sys.argv[1:]:
    if a.endswith('.npz'): go(np.load(a)['music'],48000,a.split('/')[-1])
    else:
        import soundfile as sf; x,sr=sf.read(a); go(x,sr,a.split('/')[-1])
