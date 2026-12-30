"""The moving car short. One song, one tempo (163.64), one drop: the drone hitting the back window at 16.0.
FEEL: sunny, cocky, driving with the windows shut and a drone in the car. STYLE: early sixties surf rock.
BAND: twangy guitar through a spring reverb (played here), picked bass (a recording with a warm tone under it), surf drum kit, tambourine, a combo organ after the drop.
15 bars, A minor (Am G F E, the E under the build falls to Am on the drop). The end runs into frame 0.
python3 kit.py make car_song.py out video.mp4"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','sound'))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); DUR=22.; DROP=16.; BEATS=60; NR=np.random.default_rng(8)
# ------------------------------------------------------------- the band
def string(f,d,pick=.13,bright=.62,ring=.9972,rel=.04):
    """an electric guitar string: a pick stroke running round a delay line, heard by a pickup near the bridge"""
    N=int((d+rel*2)*SR); D=SR/f-.5; k=int(D); fr=D-k; L=max(8,int(SR/f)); e=np.zeros(N); b=lfilter([bright],[1,bright-1],NR.uniform(-1,1,L)); b=b-np.roll(b,max(1,int(pick*L))); e[:L]=b/np.abs(b).max()
    a=np.zeros(k+3); a[0]=1; g=ring**(220/f); a[k:k+3]-=g*np.convolve([.5,.5],[1-fr,fr]); x=lfilter([1.],a,e); q=max(1,int(.09*L)); x=x-.75*np.r_[np.zeros(q),x[:-q]]
    return x*adsr(N,.0008,9.,1.,rel,d)
def amp(x,drive=1.7): x=np.tanh(drive*x/max(np.abs(x).max(),1e-6)); x=filt(x,150,5200); return x+.5*filt(x,1700,3300)
_c={}
def memo(f):
    def g(n,d): k=(f.__name__,n,round(d,3)); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
@memo
def twang(n,d):
    f=440*2**((n-69)/12); return amp(string(f,d)+.35*string(f*1.003,d,.2,.5))*.5
@memo
def mute(n,d): return amp(string(440*2**((n-69)/12),min(d,.11),.1,.5,.985),1.3)*.45          # palm on the strings
def chop(ch,d): return amp(sum(string(440*2**((n-69)/12),d,.16,.7,.99) for n in ch),1.5)*.45
@memo
def bass(n,d):
    x=shift(load('guitar/bass_hard_c'),n-36+.09).mean(1); m=min(len(x),int((d+.06)*SR)); x=filt(x[:m],None,2400); t=np.arange(m)/SR; f=440*2**((n-69)/12); return (.9*x/np.abs(x).max()+.4*np.sin(2*np.pi*f*t)*np.exp(-t/.4)*np.minimum(1,t/.005))*env(m,.002,.05)[:,0]
def organ(n,d):
    """a cheap sixties combo organ, thin and reedy"""
    f=440*2**((n-69)/12); N=int((d+.06)*SR); t=np.arange(N)/SR; v=1+.006*np.sin(2*np.pi*6.3*t); p=2*np.pi*f*np.cumsum(v)/SR; x=np.tanh(2.2*np.sin(p))*.5+.45*np.sin(2*p)+.3*np.sin(4*p)+.12*np.sin(8*p); return filt(x,250,4500)*adsr(N,.006,.5,.85,.04,d)*.3
def tamb(l=.05):
    n=int(l*7*SR); t=np.arange(n)/SR; x=sum(np.sin(2*np.pi*f*t+NR.random()*6) for f in (5230,6170,7410,8390,9720,11300))*.2+NR.normal(size=n)*.4; x=filt(x,4500,14500); return x/np.abs(x).max()*(np.exp(-t/l)+.5*np.exp(-np.abs(t-.028)/.012))*env(n,.001,.02)[:,0]
def spring(x,g,sec=1.9):
    """the drippy reverb of a surf amp: springs, so the highs arrive late and it rattles"""
    n=int(sec*SR); t=np.arange(n)/SR; ir=np.zeros((n,2)); r=np.random.default_rng(4)
    for c in (0,1):
        for k in range(1,16):
            a=int((.033+.004*c)*k*SR); m=n-a
            if m<100: break
            u=np.arange(m)/SR; L=.05+.012*k; f=350+3300*np.clip(u/L,0,1)**.6; ir[a:,c]+=np.sin(2*np.pi*np.cumsum(f)/SR+r.random()*6)*np.exp(-u/(L*.7))*.80**k
        ir[:,c]+=filt(r.normal(size=n),300,3600)*np.exp(-t/.34)*.10
    ir/=np.sqrt((ir**2).sum(0)); m=x.mean(1) if x.ndim==2 else x; w=np.stack([fftconvolve(m,ir[:,c])[:len(m)] for c in (0,1)],1); return x+filt(w,220,4200)*g
# ------------------------------------------------------------- the song
Am,G_,F_,E_=(33,(57,60,64)),(31,(55,59,62)),(29,(57,60,65)),(28,(56,59,64))
CH=[Am,Am,G_,G_,F_,F_,E_,E_,Am,G_,E_, Am,G_,F_,E_]                                                   # one a bar, bar 11 is the drop
RT=[(0,.45),(.5,.45),(1,.45),(1.5,.95),(2.5,.45),(3,.45),(3.5,.45)]                                    # the riff keeps this rhythm all the way
TOP={33:[57,60,64,69,64,60,59],31:[55,59,62,67,62,59,57],29:[53,57,60,65,60,57,55],28:[52,56,59,64,59,56,55]}
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,60; assert (D,s.first)==(44,0),(D,s.first)
    K=kick(150,55,.13,.6,1.3); r_=load('drums/drum_bass_hard').mean(1); K[:len(r_)]+=.6*r_[:len(K)]/np.abs(r_).max(); SN=load('drums/drum_snare_hard').mean(1); SN=SN/np.abs(SN).max(); s2=snare(190,.10,.7,.5); m=min(len(SN),len(s2)); SN=SN.copy(); SN[:m]+=.4*s2[:m]
    T1,T2,T3=[(lambda x:x/np.abs(x).max())(load(f'drums/drum_tom_{q}_hard').mean(1)) for q in ('hi','mid','lo')]; HC=load('drums/drum_cymbal_closed').mean(1); HO=load('drums/drum_cymbal_open').mean(1)[:int(.5*SR)]*env(int(.5*SR),.001,.2)[:,0]
    # the surf beat: boom, ba-bap, boom, bap. frame 0 to the end
    s.seq('kick',K,'x.....x.x.......',0,D,1.,duck=True); s.seq('kick',K,'X.x...x.X.x...x.',D,Z,1.05,duck=True)
    s.seq('snare',SN,'....x.x.....x...',0,Z,.9,.05); s.seq('snare',SN,'......o.......o.',D,Z,.7,.05)
    s.seq('tamb',tamb,'o.x.o.x.o.x.o.x.',0,Z,.7,-.35); s.seq('tamb',tamb,'.o.o.o.o.o.o.o.o',D,Z,.5,-.35)
    s.seq('ride',lambda:HC,'x.x.x.x.x.x.x.x.',8,D,.7,.35); s.seq('ride',lambda:HO,'x...x...x...x...',D,Z,.8,.35)
    for i,(r,ch) in enumerate(CH):
        b=4*i; up=b>=D; nx=CH[(i+1)%len(CH)][0]; w=nx+(1 if nx<=r else -1)
        s.notes('bass',bass,[(0,.9,r,1.),(1,.45,r,.8),(1.5,.45,r+12 if up else r+7,.75),(2,.9,r+7 if r+7<41 else r,.9),(3,.45,r,.85),(3.5,.45,w,.7)],b)
        L=[(t,d,n,1. if k in(0,3) else .85) for k,((t,d),n) in enumerate(zip(RT,TOP[r]))]
        s.notes('riff',twang,L,b,1.,-.15)
        for q in range(16): s.add('mute',mute(r+24,.1),b+q/4,(.95 if q%4==0 else .55),.4)                  # the tremolo hand
        for q in (1,1.5,3): s.add('chop',chop(ch,.16),b+q,.8,.5)
        if up:
            s.notes('riff_up',twang,[(t,d,n+12,v) for t,d,n,v in L],b,1.,.2)
            s.notes('organ',organ,[(0,1.4,list(ch),.9),(1.5,1.9,list(ch),.8),(3.5,.45,list(ch),.7)],b,1.,-.4)
        elif i>=6: s.notes('organ_soft',organ,[(0,3.8,list(ch),.8)],b,1.,-.4)                               # hinted at first
    # one build, one drop. the beat keeps going under it
    for q in range(32): s.add('trem',twang(64 if q<16 else (64,64,64,64,66,66,66,66,68,68,68,68,71,71,71,71)[q-16],.10),D-8+q/4,.25+.75*(q/31)**1.3,.1)
    s.seq('roll',T1,'x.xx',D-4,D-3,.6,-.4); s.seq('roll',T1,'x.xx',D-3,D-2,.7,-.2); s.seq('roll',T2,'xxxx',D-2,D-1,.8,.1); s.seq('roll',T3,'xxxx',D-1,D,.95,.4)
    s.seq('roll',T1,'x.xx',Z-2,Z-1,.6,-.3); s.seq('roll',T3,'xxxx',Z-1,Z,.7,.3)                              # and a small one into the first frame
    s.add('fx',crash(1.3),D,.5); s.add('fx',crash(.8),0,.25)
    gl=np.concatenate([twang(n,.045)[:int(.035*SR)] for n in range(76,50,-1)]); s.add('riff',gl*np.linspace(.9,.5,len(gl)),D+.02,.5,-.1)   # the slide down the neck, on the drop
    for k,g in (('riff',.55),('riff_up',.6),('trem',.6),('chop',.4),('mute',.18)): s.bus[k]=spring(s.bus[k],g)
    return s
LEVEL=dict(kick=-17,snare=-18.5,tamb=-28,ride=-30,bass=-16.5,riff=-16.5,riff_up=-20.5,mute=-27,chop=-25,organ=-23.5,organ_soft=-29,trem=-28,roll=-25,fx=-28)
SPACE=dict(snare=(.12,0),organ=(.1,0),organ_soft=(.15,0),tamb=(.08,0),roll=(.12,0),fx=(.15,0)); LOW=dict(riff=120,riff_up=250,mute=180,chop=250,organ=280,organ_soft=300,trem=280,tamb=3500,ride=2500,roll=90,fx=300,snare=130)
PUMP=(.12,.10); ROOM=(.5,.7); MUSIC=1.4; FX=.85; MOTOR=.27
# ------------------------------------------------------------- the real sounds on top
def log(f): P=np.load(f'{HERE}/data/{f}.npz')['P']; return P[:,0],P[:,30:34]
def effects(m):
    # motors: turns per second out of the flight logs at the moment on screen, and how slowed down it is
    A={'g':log('d_drive_gps'),'n':log('d_drive_nogps')}; ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),150.); g=np.zeros(len(ts)); rate=np.ones(len(ts)); RT_=(68.27-67.45)/2.7
    def on(t): return 67.45+(t-.3)*np.where(t<.3,1.,RT_)
    for a,b,k,f,r,v in ((0,.8,'g',lambda t:62+t,1,.7),(.8,1.4,'g',lambda t:67.62+t,1,1.),(1.4,3.,'n',lambda t:81.4+t,1,.7),(3.,5.5,'n',lambda t:80+t,1,.75),(5.5,8.,'n',lambda t:84+t,1,.8),(8.,10.5,'n',lambda t:95.9+t,1,.8),(10.5,13.,'n',lambda t:80+t,1,0.),
        (13.,16.,'g',on,RT_,.95),(16.,17.5,'g',lambda t:68.265+t,1,.9),(17.5,18.7,'g',lambda t:67.62+.42*t,.42,.9),(18.7,20.5,'g',lambda t:69.75+.33*t,.33,.8),(20.5,21.3,'g',lambda t:73.4+.05*t,1,.6),(21.3,22.,'g',lambda t:61.3+t,1,.7)):
        q=(ts>=a)&(ts<b); u=ts[q]-a; T,R=A[k]; rps[q]=np.stack([np.interp(f(u),T,R[:,i]) for i in range(4)],1); g[q]=v*np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b==DUR),0,1); rate[q]=r
    q=(ts>=13)&(ts<13.3); rate[q]=1; q=(ts>=20.95)&(ts<21.3); g[q]*=.6; m.motors(ts,rps,rate,g)
    # the road under the car, quieter in slow motion
    r=np.random.default_rng(6); t=np.arange(m.n)/SR; x=filt(r.normal(size=(m.n,2)),45,240)+.12*filt(r.normal(size=(m.n,2)),500,1800); lv=np.interp(t,[0,8.05,8.6,9.6,10.45,10.55,13.2,13.6,15.95,16.0,17.45,17.55,20.45,20.55,22],[1,1,.6,.12,.05,.9,.9,.35,.35,1,1,.45,.45,1,1]); m.b['amb'][:m.n]+=x/x.std()*.075*lv[:,None]
    m.whoosh(.95,.55,-2,.5,-.6)                                                                          # it lurches back
    # braking: tyres, everything swings forward, the drone knocks on the windscreen
    n=int(1.1*SR); u=np.arange(n)/SR; f=1050-260*u+22*np.sin(2*np.pi*27*u)+14*filt(r.normal(size=n),None,60)*8; sq=filt(np.tanh(2*(np.sin(2*np.pi*np.cumsum(f)/SR)+.6*np.sin(2*np.pi*np.cumsum(f*1.34)/SR)))+.5*r.normal(size=n),700,4200)*np.minimum(1,u/.05)*np.exp(-u/.5); m.add(sq,8.06,.075,-.2,'fx',.2)
    m.whoosh(8.45,.5,-1,-.5,.7); m.hit('glass',8.70,.38,.5,-3) if 0 else (m.play('hits/glass_medium_001',8.70,.30,.5,-5,hi=5000),m.play('hits/plate_light_002',8.70,.5,.5,-3),m.play('hits/generic_light_001',8.98,.3,.45,-2))
    m.play('hits/cloth2',10.62,.4,-.1); m.play('hits/metalclick',11.25,.22,.2)                           # grabbed, and the remote comes up
    m.play('hits/metallatch',13.30,.65,.1,2); m.add(bell(88,.2,2.,.6,.16),13.32,.16,.1,'fx',.2)              # the switch
    m.whoosh(14.9,.55,-9,.6,-.7); m.whoosh(15.75,.5,-5,.4,-.8)
    m.play('hits/glass_heavy_002',16.0,.42,-.2,-7,hi=5200); m.play('hits/punch_heavy_001',16.0,.6,0,-4); m.hit('drone',16.0,.75,-.1,-1); m.play('hits/plate_medium_001',16.36,.3,-.1,-2); m.play('hits/generic_light_003',16.72,.25,-.1)
    m.play('hits/perc_snap',17.52,.4,0,-4); m.add(bell(76,.2,3.,1.,.3),17.53,.14,0,'fx',.25)                # the pin
    m.whoosh(18.7,.35,-3,.7,-.4); m.play('hits/perc_snap2',20.72,.5,-.1,3); m.play('hits/cloth3',20.68,.4,-.1) ; m.whoosh(21.3,.35,2)      # peeled off the glass, back to the start
