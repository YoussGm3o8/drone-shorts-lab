"""own beat and level check on the music alone: is the beat there all the way, any silence, any loudness jump"""
import sys,numpy as np
from scipy.signal import stft
x=np.load(sys.argv[1])['music'].mean(1); BPM=52/23.2*60; f,t,S=stft(x,48000,nperseg=1024,noverlap=1024-480); M=np.log1p(300*np.abs(S)); o=np.maximum(0,np.diff(M,axis=1)).mean(0); fps=100.; o=o-np.convolve(o,np.ones(40)/40,'same')
lag=60/BPM*fps; w=300; r=[]
for i in range(0,len(o)-w,25):
    a=o[i:i+w]-o[i:i+w].mean(); ac=np.correlate(a,a,'full')[w-1:]; ac=ac/ac[0]; k=int(round(lag)); r.append(max(ac[k-1:k+2].max(),ac[int(2*lag)-1:int(2*lag)+3].max()))
r=np.array(r); h=9600; L=np.array([10*np.log10((x[i:i+2*h]**2).mean()+1e-12) for i in range(0,len(x)-2*h,h)])
print('pulse min %.2f mean %.2f, lost %d of %d windows'%(r.min(),r.mean(),(r<.18).sum(),len(r))); print('level each .8 s:',[round(float(v),1) for v in L[::4]])
q=np.sqrt(np.convolve(x**2,np.ones(2400)/2400,'same'))[::480]; print('quietest 50 ms: %.1f dB under the middle'%(20*np.log10(np.median(q)/np.sort(q)[5])))
