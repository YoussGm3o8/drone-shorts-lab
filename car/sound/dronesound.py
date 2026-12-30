"""Sound for the drone shorts, from recorded samples. Only the motors are computed, from the logged motor speeds.

    m = Mix(17.5)
    m.motors(ts, rps, rate, gain)         logged rps, and how fast the film runs (1 = real time, .05 = slow motion)
    m.play('hits/glass_heavy_001', 3.70)  one recording
    m.hit('glass', 3.70)                  layered recordings of one material, never the same twice
    m.save('out.wav')
"""
import os, sys, glob, subprocess, functools, numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly, lfilter
SR=48000; HERE=os.path.dirname(os.path.abspath(__file__)); LIB=os.path.join(HERE,'samples')
NOTE={'C':0,'Cs':1,'D':2,'Ds':3,'E':4,'F':5,'Fs':6,'G':7,'Gs':8,'A':9,'As':10,'B':11}
def midi(n): return NOTE[n[:-1]]+12*(int(n[-1])+1) if isinstance(n,str) else n
def hz(n): return 440*2**((midi(n)-69)/12)
def filt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'highpass',fs=SR,output='sos'),x,axis=0)
    if hi: x=sosfilt(butter(o,min(hi,SR*.45),'lowpass',fs=SR,output='sos'),x,axis=0)
    return x
@functools.lru_cache(None)
def load(name):
    """stereo, peak 1, starts right on the sound so a hit lands on its frame"""
    b=subprocess.run(['ffmpeg','-v','error','-i',f'{LIB}/{name}.flac','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout
    x=np.frombuffer(b,np.float32).reshape(-1,2).astype(float); x=x-x.mean(0); a=np.abs(x).max(1); p=a.max(); i=max(0,int(np.argmax(a>p*.04))-48); x=x[i:]/p; n=min(len(x),240); x[-n:]*=np.linspace(1,0,n)[:,None]; return x
def shift(x,st):
    """play it faster or slower, like tape: pitch and length move together"""
    if abs(st)<1e-3: return x
    r=2**(st/12); n=int(len(x)/r); t=np.arange(n)*r; i=np.minimum(t.astype(int),len(x)-2); f=(t-i)[:,None]; 
    if r>1.05: x=sosfiltfilt(butter(4,min(.45*SR,.45*SR/r),'lowpass',fs=SR,output='sos'),x,axis=0)
    return x[i]*(1-f)+x[i+1]*f
def pan2(x,p):
    if x.ndim==1: x=x[:,None].repeat(2,1)
    a=(p+1)*np.pi/4; return x*np.array([np.cos(a),np.sin(a)])*2**.5
def env(n,a=.002,r=.02):
    e=np.ones(n); k=min(n,int(a*SR)); e[:k]=np.linspace(0,1,k); k=min(n,int(r*SR)); 
    if k: e[-k:]*=np.linspace(1,0,k)**1.5
    return e[:,None]
def room(sec,bright,seed=5,pre=.012):
    """a real space loses its treble first: four bands, each with its own decay"""
    r=np.random.default_rng(seed); n=int(sec*1.6*SR); t=np.arange(n)/SR; o=np.zeros((n,2))
    for lo,hi,k in ((120,400,1.),(400,1500,.85),(1500,4500,.55),(4500,11000,.28)): o+=filt(r.normal(size=(n,2)),lo,hi)*np.exp(-6.9*t/(sec*k))[:,None]*(bright if lo>1000 else 1)
    p=int(pre*SR); o=np.r_[np.zeros((p,2)),o]; 
    for d,g in ((.017,.5),(.031,-.35),(.047,.28),(.071,.2)): i=int(d*SR); o[i]+=g*np.array([1,-.8])*np.sqrt((o**2).sum()/2)*.35
    return o/np.sqrt((o**2).sum()/2)
def lufs(x,block=False):
    b,a=[1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585]; y=lfilter(b,a,x,axis=0); y=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0)
    n,h=int(.4*SR),int(.1*SR); c=np.cumsum(np.r_[np.zeros((1,2)),y**2],0); k=np.arange(0,len(y)-n,h); p=((c[k+n]-c[k])/n).sum(1); L=-.691+10*np.log10(p+1e-12)
    g=p[L>-70]; g=p[L>-.691+10*np.log10(g.mean())-10]; v=-.691+10*np.log10(g.mean()); return (v,L) if block else v
def limiter(x,ceil=.84,look=.004,rel=.09):
    """turns down just before a peak instead of crushing it. checked at 4x so nothing clips after the AAC step"""
    u=np.abs(resample_poly(x,4,1,axis=0)).max(1); n=len(x); u=u[:n*4].reshape(n,4).max(1); g=np.minimum(1,ceil/np.maximum(u,1e-9)); L=int(look*SR)
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    m=minimum_filter1d(g,2*L+1); k=np.exp(-1/(rel*SR)); o=np.empty(n); s=1.
    for i in range(n): s=min(m[i],1-(1-s)*k); o[i]=s
    return x*np.minimum(uniform_filter1d(o,L),m)[:,None]
# ------------------------------------------------------------------ what each material is made of: name, level, semitones, delay, lowpass
MAT=dict(
 paper=[('card_fan_1',1.,-5,0,None),('bookflip2',.9,-3,.004,None),('card_shove_2',.8,-6,.015,None),('soft_heavy_00?',.75,2,0,None),('cards_pack_open_1',.5,-4,.03,None)],
 glass=[('glass_heavy_00?',1.,0,0,None),('glass_medium_00?',1.,3,.003,None),('glass_medium_00?',.8,-4,.011,None),('glass_light_00?',.8,-7,.006,None),('plate_heavy_00?',.5,3,0,None),('perc_impact2',.8,2,0,None)],
 card=[('soft_heavy_00?',1.,3,0,None),('wood_medium_00?',.55,-3,.002,1800),('bookplace2',.9,-7,.004,2600),('perc_impact1',.8,1,0,2500),('plank_medium_00?',.7,-2,.012,2200)],
 brick=[('perc_impact1',1.,-2,0,None),('perc_door',.55,4,.0,None),('mining_00?',1.1,2,.004,None),('perc_impact2',1.,-3,.002,None),('metal_heavy_00?',.7,-3,0,None),('plate_heavy_00?',.7,-2,.01,None)],
 drone=[('tin_medium_00?',.8,2,0,None),('plate_light_00?',1.,3,.004,None),('metal_light_00?',.4,-3,.01,None),('perc_snap',.6,-3,.002,None)])
RAIN=dict(glass=(['glass_light_00?','glass_medium_00?'],(-2,14),2500),card=(['wood_light_00?','soft_medium_00?','bookplace3','plank_medium_00?'],(-8,0),None),brick=(['footstep_concrete_00?','mining_00?','plank_medium_00?','die_throw_1','die_throw_3'],(-6,7),None),drone=(['plate_light_00?','tin_medium_00?','die_throw_2','metal_light_00?'],(0,10),500),paper=(['card_slide_1','card_slide_3','card_slide_6','bookflip3'],(-5,3),400))
class Mix:
    def __init__(s,dur,seed=1,space=(.9,.8)):
        s.dur=dur; s.n=int(dur*SR); s.N=s.n+4*SR; s.b={k:np.zeros((s.N,2)) for k in ('fx','motor','music','amb')}; s.v={k:np.zeros((s.N,2)) for k in s.b}; s.r=np.random.default_rng(seed); s.dips=[]; s.mutes=[]; s.space=space; s.cues=[]; s.last={}
    def add(s,x,t,g=1.,p=0.,bus='fx',send=.0):
        i=int(round(t*SR)); x=pan2(x,p)*g
        if i<0: x=x[-i:]; i=0
        x=x[:max(0,s.N-i)]; s.b[bus][i:i+len(x)]+=x
        if send: s.v[bus][i:i+len(x)]+=x*send
    def pick(s,pat):
        """'glass_light_00?' takes one of the recordings, not the one it took last time"""
        if '?' not in pat: return pat
        f=sorted(os.path.basename(q)[:-5] for q in glob.glob(f'{LIB}/hits/{pat}.flac')); f=[q for q in f if q!=s.last.get(pat)]; s.last[pat]=f[s.r.integers(len(f))]; return s.last[pat]
    def play(s,name,t,g=1.,p=0.,st=0.,lo=None,hi=None,a=.0005,length=None,rel=.03,bus='fx',send=.12,rev=False):
        x=shift(load(name),st); 
        if length: x=x[:int(length*SR)]
        if rev: x=x[::-1]
        if lo or hi: x=filt(x,lo,hi)
        s.add(x*env(len(x),a,rel),t,g,p,bus,send)
    def hit(s,mat,t,g=1.,p=0.,st=0.,send=.22,duck=True):
        for n,k,q,d,hi in MAT[mat]: s.play('hits/'+s.pick(n),t+d*s.r.uniform(.6,1.4),g*k*s.r.uniform(.85,1.1),np.clip(p+s.r.uniform(-.25,.25),-1,1),st+q+s.r.uniform(-.8,.8),hi=hi,send=send)
        if duck: s.dips.append((t,g))
        s.cues.append((t,mat))
    def rain(s,mat,t,dur,n,g=.3,st=0.,fall=1.6,p=0.,wide=.8,send=.15):
        """the pieces coming down: many single recordings, thick at first, then one by one"""
        names,(a,b),lo=RAIN[mat]
        for u in np.sort(s.r.random(n))**fall: s.play('hits/'+s.pick(names[s.r.integers(len(names))]),t+u*dur,g*s.r.uniform(.25,1)*(1-.65*u),np.clip(p+s.r.uniform(-wide,wide),-1,1),st+s.r.uniform(a,b),lo=lo,send=send)
    def whoosh(s,t,g=.6,st=0.,p0=-.6,p1=.6):
        """t is the middle"""
        x=shift(load('hits/perc_swoosh'),st); k=np.argmax(np.convolve(np.abs(x).mean(1),np.ones(960)/960,'same')); u=np.linspace(p0,p1,len(x)); a=(u+1)*np.pi/4; s.add(x*np.c_[np.cos(a),np.sin(a)]*2**.5*env(len(x),.01,.05),t-k/SR,g,0,'fx',.15)
    def motors(s,ts,rps,rate,gain,blades=2,poles=7,arm=(-.35,.35,-.2,.2),tone=1.):
        """four motors at the logged speed. in slow motion the picture runs slower, so the blades do too: a buzz turns into single chops"""
        t=np.arange(s.n)/SR; rps=np.asarray(rps,float); rps=rps if rps.ndim==2 else rps[:,None].repeat(4,1); R=np.interp(t,ts,rate); G=np.interp(t,ts,gain); r=np.random.default_rng(7); out=np.zeros((s.n,2)); base=max(np.median(rps),1)
        slow=np.clip((.5-R)/.4,0,1); w=R**.30                                   # the whirr keeps some pitch in slow motion, the chops slow down for real
        nz=[filt(r.normal(size=s.n),lo,hi) for lo,hi in ((250,900),(900,2600),(2600,9000))]; nz=[q/q.std() for q in nz]
        for i in range(4):
            q=np.interp(t,ts,rps[:,i]); wob=np.interp(t,np.arange(0,s.dur+1,.09),r.normal(0,.011,len(np.arange(0,s.dur+1,.09)))); q=q*(1+wob); l=(q/base)**2
            f=q*blades*w; ph=np.cumsum(f)/SR+r.random(); hum=sum(a*np.sin(2*np.pi*k*ph+k*1.7*i) for k,a in ((1,.55),(2,1.),(3,.62),(4,.45),(5,.25),(6,.2),(8,.12),(11,.06)))
            e=np.cumsum(q*poles*w)/SR; whine=.10*np.sin(2*np.pi*6*e)+.06*np.sin(2*np.pi*2*e)
            c=np.cumsum(q*blades*R)/SR+i*.045; k=9.; chop=np.exp(k*(np.cos(2*np.pi*c)-1)); chop=chop*np.interp(t,ts,(rps[:,i]>base*.25)*1.)
            deep=1-slow*.93*(1-chop); near=(1.,.55,.4,.3)[i]; air=(nz[1]*.35*l+nz[2]*.15*l)*deep; body=(nz[0]*1.0+nz[1]*.45+nz[2]*.12)*chop
            x=near*(tone*hum*l*.16*(1+.5*slow)*deep+whine*l*tone*(1-.7*slow)*deep+air*.10+body*(.05+.50*slow)*np.sqrt(l))
            out+=pan2(x*G,arm[i]*(1 if i else .4))
        s.b['motor'][:s.n]+=out; s.v['motor'][:s.n]+=out*.06
    def wind(s,ts,g):
        r=np.random.default_rng(3); t=np.arange(s.n)/SR; gust=np.interp(t,np.arange(0,s.dur+1,.35),np.clip(r.normal(.7,.25,len(np.arange(0,s.dur+1,.35))),.2,1.3)); x=filt(r.normal(size=(s.n,2)),180,1100); s.b['amb'][:s.n]+=x/x.std()*.05*(gust*np.interp(t,ts,g))[:,None]
    def hush(s,a,b,buses=('music','motor','amb'),fall=.03,verb=True): s.mutes.append((a,b,buses,fall,verb))
    def mix(s,duck=(.45,.35,.28)):
        t=np.arange(s.N)/SR; D=np.ones(s.N)
        for h,g in s.dips: u=t-h; D=np.minimum(D,1-min(1,g)*np.where(u<-.01,0,np.exp(-np.maximum(u,0)/duck[2])))
        ir=room(*s.space); out=np.zeros((s.N,2)); s.stems={}
        for k in s.b:
            x=s.b[k]+np.stack([fftconvolve(s.v[k][:,c],ir[:,c])[:s.N] for c in (0,1)],1)
            if k=='music': x=.82*x+.18*filt(x,110); x=filt(x,48); x=x*(1-duck[0]*(1-D))[:,None]
            if k in('motor','amb'): x=x*(1-duck[1]*(1-D))[:,None]
            for a,b,w,f,_ in s.mutes:
                if k in w: e=np.interp(t,[a-f,a,b,b+.012],[1,0,0,1]); x=x*e[:,None]
            s.stems[k]=x[:s.n]; out+=x
        out=out[:s.n]; m=int(.006*SR); out[-m:]*=np.linspace(1,0,m)[:,None]; return filt(out,32)
    def save(s,f,target=-14.):
        x=s.mix(); 
        for _ in range(4): x=x*10**((target-lufs(x))/20); y=limiter(x); x=x*10**((target-lufs(y))/20) if abs(target-lufs(y))>.15 else x
        y=limiter(x); import soundfile as sf; sf.write(f,y,SR,subtype='PCM_16'); s.out=y; print(os.path.basename(f),'LUFS %.1f'%lufs(y),'peak %.2f'%np.abs(y).max()); return y
# ------------------------------------------------------------------ instruments
@functools.lru_cache(None)
def orch():
    d={}
    for f in glob.glob(LIB+'/orchestra/*.flac'):
        a=os.path.basename(f)[:-5].split('_')
        if a[0] in('spic','horn','tbn','tuba','vln'): d.setdefault(a[0],{}).setdefault(midi(a[1]),{}).setdefault(a[2],[]).append('orchestra/'+os.path.basename(f)[:-5])
    return d
def inst(m,which,note,t,length,g=1.,p=0.,loud=True,a=.004,rel=.08,lead=0.,send=.3,bend=0.,hi=None):
    """one note from the nearest recorded one"""
    n=midi(note); D=orch()[which]; k=min(D,key=lambda q:abs(q-n)); vs=sorted(D[k]); fs=D[k][vs[-1] if loud else vs[0]]; f=fs[m.r.integers(len(fs))]; x=shift(load(f),n-k)
    if bend: q=np.cumsum(2**(np.interp(np.arange(len(x)),[0,.35*length*SR,length*SR],[0,0,bend])/12)); i=np.minimum(q,len(x)-2).astype(int); x=x[i]
    x=x[int(lead*SR):][:int((length+rel)*SR)]; 
    if hi: x=filt(x,None,hi)
    m.add(x*env(len(x),a,rel),t,g,p,'music',send)
