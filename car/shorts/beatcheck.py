"""is the beat always there, does the music ever stop? the kit's ears.flow without librosa"""
import sys,numpy as np,subprocess
from scipy.signal import stft,resample_poly
def load(f):
    if f.endswith('.npz'): x=np.load(f)['music'].mean(1); return resample_poly(x,1,3)
    return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True).stdout,np.float32)
def flow(x):
    f,t,S=stft(x,16000,nperseg=1024,noverlap=768); M=np.abs(S); e=np.r_[0,np.geomspace(60,7800,41)]; B=np.stack([M[(f>=a)&(f<max(b,a+17))].mean(0) for a,b in zip(e[:-1],e[1:])]); L=np.log10(1e4*B/B.max()+1); o=np.maximum(0,np.diff(L,axis=1)).mean(0); fps=16000/256
    r=10*np.log10((M**2).sum(0)+1e-12); sil=(r<np.median(r)-20).sum()/fps; W=int(3*fps); lag=np.arange(int(60/190*fps),int(60/70*fps)+1); T=[]
    for i in range(0,len(o)-W,8):
        w=o[i:i+W]; w=(w-w.mean())*np.hanning(W); a=np.correlate(w,w,'full')[W-1:]; a=a/(a[0]+1e-9)/(1-np.arange(W)/W); T.append(a[lag])
    T=np.array(T); k=np.argmax(T.mean(0)); p=T[:,max(0,k-1):k+2].max(1); return dict(bpm=round(60*fps/lag[k],1),pulse_mean=round(p.mean(),2),pulse_min=round(p.min(),2),at=round(np.argmin(p)*8/fps+1.5,1),silent_s=round(sil,2))
for f in sys.argv[1:]: print(f.split('/')[-1],flow(load(f)))
