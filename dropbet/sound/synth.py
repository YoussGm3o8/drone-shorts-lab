"""Synth, drum machine and mixing for songs that need a modern electronic sound. Everything is computed here, plus the free recordings in samples/.
A Track has one tempo from first to last frame. Parts are written in beats. Layers come and go on bar lines, nothing restarts."""
import numpy as np
from scipy.signal import fftconvolve
from dronesound import SR,filt,load,shift,pan2,env,room,midi,lufs
def saw(f,ph0=0.):
    """clean saw wave (polyBLEP), f in Hz per sample"""
    dt=f/SR; p=(np.cumsum(dt)+ph0)%1; y=2*p-1; a=p<dt; t=p[a]/dt[a]; y[a]-=t+t-t*t-1; b=p>1-dt; t=(p[b]-1)/dt[b]; y[b]-=t*t+t+t+1; return y
def adsr(n,a,d,s,r,hold):
    t=np.arange(n)/SR; e=np.minimum(1,t/max(a,1e-4))*(s+(1-s)*np.exp(-np.maximum(0,t-a)/d)); return e*np.where(t>hold,np.exp(-(t-hold)/r*3),1)
def sweep(x,fc,q=None,typ='low'):
    """filter whose cutoff moves: fc is one value per sample. blends a ladder of fixed filters, so it never clicks"""
    F=np.geomspace(90,17000,13); k=np.clip(np.interp(np.log(fc),np.log(F),np.arange(13)),0,12); out=np.zeros_like(x); sh=(slice(None),None) if x.ndim==2 else slice(None)
    for i,f in enumerate(F):
        w=np.maximum(0,1-np.abs(k-i))
        if w.max()>0: y=filt(x,None,f) if typ=='low' else filt(x,f,None); out+=y*w[sh]
    return out
R=np.random.default_rng(12)
# ---------------------------------------------------------------- drums, mono, peak about 1
def kick(top=190,low=48,dec=.20,click=.5,drive=1.6):
    n=int(.42*SR); t=np.arange(n)/SR; f=low+(top-low)*np.exp(-t/.022)+260*np.exp(-t/.003); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-np.maximum(0,t-.03)/dec); x+=click*filt(R.normal(size=n),1800,8000)*np.exp(-t/.003)*.5; x=np.tanh(drive*x)/np.tanh(drive); return x*env(n,.0004,.05)[:,0]
def snare(tone=195,dec=.13,bright=1.,body=.7):
    n=int(.4*SR); t=np.arange(n)/SR; b=np.sin(2*np.pi*np.cumsum(tone+120*np.exp(-t/.012))/SR)*np.exp(-t/.07)+.5*np.sin(2*np.pi*np.cumsum(tone*1.6+80*np.exp(-t/.01))/SR)*np.exp(-t/.05); no=filt(R.normal(size=n),900,11000); no=no/no.std()*.33*(np.exp(-t/dec)+.8*np.exp(-t/.012)); s=load('drums/drum_snare_hard').mean(1); s=np.pad(s,(0,max(0,n-len(s))))[:n]*np.exp(-t/.16); x=body*b+bright*no+.55*s; return np.tanh(1.5*x)*env(n,.0004,.06)[:,0]
def clap():
    n=int(.35*SR); t=np.arange(n)/SR; no=filt(R.normal(size=(n,2)),850,7500); e=sum(np.where(t>=d,np.exp(-(t-d)/.007),0) for d in (0,.010,.021))+np.where(t>=.03,np.exp(-(t-.03)/.085),0)*.9; x=no/no.std()*.4*e[:,None]; return np.tanh(1.3*x)
def hat(dec=.03,lo=7000):
    n=int((dec*6+.02)*SR); t=np.arange(n)/SR; x=sum(np.sign(np.sin(2*np.pi*f*t+R.random()*6)) for f in (3170,4310,5270,6190,7630,8570))*.12+R.normal(size=n)*.45; x=filt(x,lo,15500,3); return x/np.abs(x).max()*np.exp(-t/dec)*env(n,.0005,.01)[:,0]
# ---------------------------------------------------------------- the track
class Track:
    def __init__(s,dur,bpm,off=0.,seed=3):
        s.dur=dur; s.bpm=bpm; s.b=60/bpm; s.off=off; s.n=int(dur*SR); s.N=s.n+3*SR; s.bus={}; s.snd={}; s.kicks=[]; s.r=np.random.default_rng(seed); s.log=[]; s.last=dur
    def T(s,beat): return s.off+beat*s.b
    def B(s,name):
        if name not in s.bus: s.bus[name]=np.zeros((s.N,2)); s.snd[name]=[0.,0.]
        return s.bus[name]
    def add(s,name,x,beat,g=1.,p=0.,t=None):
        b=s.B(name); i=int(round((s.T(beat) if t is None else t)*SR)); x=pan2(x,p)*g
        if i<0: x=x[-i:]*np.minimum(1,np.arange(len(x)+i)/200)[:,None]; i=0
        x=x[:max(0,s.N-i)]; b[i:i+len(x)]+=x
    def seq(s,name,snd,pat,b0,b1,g=1.,p=0.,div=4,swing=0.,hum=.10,duck=False):
        """pat: one letter per step. x full, o ghost, X accent, . nothing"""
        lv={'x':.85,'X':1.05,'o':.38,'-':.6}; i=0
        while b0+i/div<b1-1e-6:
            c=pat[i%len(pat)]
            if c in lv:
                b=b0+i/div+(swing/div if i%2 else 0); y=snd() if callable(snd) else snd; s.add(name,y,b,g*lv[c]*(1+s.r.uniform(-hum,hum)),p); s.log.append((name,b))
                if duck: s.kicks.append((s.T(b),lv[c]))
            i+=1
    def notes(s,name,voice,L,b0=0.,g=1.,p=0.,**k):
        """L: (beat, length in beats, note or list of notes, level)"""
        for q in L:
            b,d,n=q[:3]; v=q[3] if len(q)>3 else 1.
            for m in (n if isinstance(n,(list,tuple)) else [n]): s.add(name,voice(midi(m),d*s.b,**k),b0+b,g*v,p); s.log.append((name,b0+b,midi(m)))
    def curve(s,pts):
        """(beat, value) points joined up, one value per sample"""
        t=(np.arange(s.N)/SR-s.off)/s.b; return np.interp(t,*np.array(pts,float).T)
    def pump(s,depth=.6,rel=.16):
        """everything but the drums dips a little on each kick"""
        t=np.arange(s.N)/SR; o=np.ones(s.N)
        for k,g in s.kicks: i=int(k*SR); j=min(s.N,i+int(.5*SR)); u=np.maximum(0,t[i:j]-k); o[i:j]=np.minimum(o[i:j],1-depth*g*np.exp(-(u/rel)**1.6)*np.minimum(1,u/.003+.2))
        return o
    def delay(s,x,beats,fb=.4,n=5,hi=5000):
        d=int(beats*s.b*SR); o=np.zeros_like(x)
        for k in range(1,n+1): y=x[:-d*k] if d*k<len(x) else x[:0]; o[d*k:]+=(y if k%2 else y[:,::-1])*fb**k
        return filt(o,250,hi)
    def mixdown(s,level,space={},low={},pump=(.5,.17),drive=1.0,size=1.3,tilt=1.,dly=.75):
        """level: loudness of each layer in LUFS on its own. space: (reverb, echo). low: cut below this. the tail runs over into the first frame"""
        P=s.pump(*pump); o=np.zeros((s.N,2)); st={}
        for k,x in s.bus.items():
            x=x.copy()
            if k in low: x=filt(x,low[k])
            v,d=space.get(k,(0,0)); w=0
            if d: w=w+s.delay(x,dly,.42,5,4200)*d*1.6
            if v: w=w+filt(verb(x,size,.8),300)*v
            x=x+w
            q=dict(bass=.85,pad=.7,lead=.45,pluck=.35,bell=.3,arp=.45).get(k,0)
            if q: x=x*(1-q+q*P)[:,None]
            x=x*10**((level[k]-lufs(x[:s.n]))/20); st[k]=x; o+=x
        o=o-.55*filt(o,None,62)+.5*filt(o,2200)*tilt; n=s.n; o[:s.N-n]+=o[n:]; o=o[:n]; o=filt(glue(o,drive),30); return o*10**((-15-lufs(o))/20),st
# ---------------------------------------------------------------- voices
def supersaw(n,d,k=7,det=.16,fc=6000,a=.005,rel=.12,dec=.6,sus=.75,wide=.9,fenv=0.):
    N=int((d+rel*2)*SR); f=440*2**((n-69)/12); o=np.zeros((N,2)); 
    for i in range(k): q=(i-(k-1)/2)/((k-1)/2 or 1); o+=pan2(saw(np.full(N,f*2**(q*det/12)),R.random()),q*wide*(1 if i%2 else -1))*(1 if abs(q)<.1 else .7)
    o=o/k**.5; t=np.arange(N)/SR; o=sweep(o,np.clip(fc*(1+fenv*np.exp(-t/.09)),95,16500)) if fenv else filt(o,None,fc); return o*adsr(N,a,dec,sus,rel,d)[:,None]*.5
def pluck(n,d,fc=900,fenv=6.,dec=.12,k=3,det=.10): return supersaw(n,min(d,.35),k,det,fc,.002,.10,dec,.0,.5,fenv)
def sub808(n,d,drive=2.2,dec=.9,punch=1.,glide=None,rel=.05):
    N=int((d+rel*2)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); g=np.full(N,f)*(1+1.6*punch*np.exp(-t/.018)); 
    if glide is not None: g=g*2**((glide-n)/12*np.clip((t-d*.45)/(d*.3),0,1))
    x=np.sin(2*np.pi*np.cumsum(g)/SR); e=adsr(N,.002,dec,.0,rel,d); y=np.tanh(drive*x*e)+.18*np.tanh(6*x*e); return filt(y,28,3200)*.7
def reese(n,d,det=.22,fc=900,drive=1.6,rel=.03,mov=.5):
    N=int((d+rel*2)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); a,b,c=[saw(np.full(N,f*2**(q*det/12)),R.random()) for q in (-1,0,1)]; m=filt(np.stack([a+.6*b,c+.6*b],1),150,None); m=np.tanh(drive*filt(m,None,fc)); s=np.sin(2*np.pi*f*t)*.9; return (m*.42+s[:,None]*.55)*adsr(N,.004,1.,.95,rel,d)[:,None]
def lead(n,d,fc=3500,drive=1.8,rel=.10,vib=.12,glide=None):
    N=int((d+rel*2)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12)*2**(vib*np.sin(2*np.pi*5.4*t)*np.clip((t-.18)/.2,0,1)/12); 
    if glide is not None: f=f*2**((glide-n)*np.exp(-t/.03)/12)
    x=saw(f)+.8*saw(f*1.006,.3)+.6*np.sign(np.sin(2*np.pi*np.cumsum(f/2)/SR)); x=np.tanh(drive*filt(x,120,fc)*.6); return x*adsr(N,.004,.5,.7,rel,d)*.6
def bell(n,d,ratio=3.5,ix=2.2,dec=.55):
    N=int((dec*4)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); x=np.sin(2*np.pi*f*t+ix*np.exp(-t/.12)*np.sin(2*np.pi*f*ratio*t))+.4*np.sin(4*np.pi*f*t)*np.exp(-t/.1); return x*np.exp(-t/dec)*env(N,.001,.05)[:,0]*.6
def riser(sec,lo=400,hi=9000,g=1.):
    n=int(sec*SR); u=np.arange(n)/n; x=sweep(R.normal(size=(n,2))*.3,lo*(hi/lo)**u,typ='low'); x=filt(x,250); return x*(u**2)[:,None]*g*env(n,.01,.012)
def crash(dec=1.1): n=int(dec*3.5*SR); t=np.arange(n)/SR; x=filt(R.normal(size=(n,2)),3500,14000); s=load('drums/drum_cymbal_hard'); s=np.pad(s,((0,max(0,n-len(s))),(0,0)))[:n]; return (x/x.std()*.12*np.exp(-t/dec*2.2)[:,None]+.7*s)*env(n,.001,.3)
def verb(x,sec=1.6,bright=.8,seed=9): ir=room(sec,bright,seed); return np.stack([fftconvolve(x[:,c],ir[:,c])[:len(x)] for c in (0,1)],1)
def glue(x,drive=1.): p=np.percentile(np.abs(x).max(1),99.5); y=x/p*drive; return np.tanh(y*.9)/.9*p/drive
