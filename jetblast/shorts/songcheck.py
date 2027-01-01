"""is the beat always there, is it ever silent, how loud is each bar, and does the end run into the start.  python songcheck.py song/jet_song_stems.npz"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sound'))); import numpy as np; from dronesound import SR; from scipy.signal import stft
Q=np.load(sys.argv[1]); x=Q['music'].mean(1); f,t,Z=stft(x,SR,nperseg=1024,noverlap=768); M=np.log1p(200*np.abs(Z)); O=np.maximum(0,np.diff(M,axis=1)).sum(0); O=np.maximum(O-np.convolve(O,np.ones(60)/60,'same'),0); t=t[1:]; b=.4; db=lambda q:10*np.log10((q**2).mean()+1e-9)
mid=lambda q:None
for a in list(range(0,48,4))+[48]: e=min(a+4,50); w=(t>=a*b)&(t<e*b); q=x[int(a*b*SR):int(e*b*SR)]; print('bar %2d'%(a//4),'grid %.2f'%(np.abs((O[w]*np.exp(4j*np.pi*t[w]/b)).sum())/O[w].sum()),'loud %.1f'%db(q),'quietest tenth %.1f'%min(db(q[i:i+SR//10]) for i in range(0,len(q)-SR//10,SR//10)),'bright %.0f Hz'%((np.abs(np.fft.rfft(q))**2*np.fft.rfftfreq(len(q),1/SR)).sum()/(np.abs(np.fft.rfft(q))**2).sum()))
print({k:round(db(v),1) for k,v in Q.items()})
