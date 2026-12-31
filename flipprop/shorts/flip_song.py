"""The upside down propeller short. One song, one tempo (112.5), one drop: the drone falling at 17.07 s. The same song under all five openings.
FEEL: a sunny street court, cheeky, showing off. STYLE: nineties street funk, a breakbeat with a DJ.
BAND: chopped breakbeat, fuzzy round bass with a filter that says wow, wah guitar, turntable scratches, short trombone and horn stabs, cowbell on the drop.
10 bars, E minor going to A7. The riff climbs. In the two bars before the drop the same riff is played UPSIDE DOWN, on the drop both play together.
python3 kit.py make flip_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os,glob; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); BT=16/30; DUR=40*BT; DROP=32*BT; BEATS=40; NR=np.random.default_rng(11); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12)
_c={}
def memo(f):
    def g(n,d): k=(f.__name__,n,round(d,3)); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
# ------------------------------------------------------------- the band
def wow(x,f0,f1,t1,q=.35,f2=None):
    """a band that slides: the wah pedal. short blocks, crossfaded by the filter's own memory"""
    n=len(x); t=np.arange(n)/SR; f=f0+(f1-f0)*np.sin(np.pi/2*np.clip(t/t1,0,1)); f=f if f2 is None else np.where(t>t1,f1+(f2-f1)*np.clip((t-t1)/t1,0,1),f); lo=bp=0.; o=np.empty(n); F=2*np.sin(np.pi*np.minimum(f,7000)/SR)
    for i in range(n): lo+=F[i]*bp; hi=x[i]-lo-q*bp; bp+=F[i]*hi; o[i]=bp+.25*lo
    return o
@memo
def bass(n,d):
    f=hz_(n); m=int((d+.05)*SR); t=np.arange(m)/SR; p=2*np.pi*f*t; x=np.tanh(3.2*(np.sin(p)+.45*np.sin(2*p+.4)+.25*np.sin(3*p)))+.18*np.sign(np.sin(p)); y=wow(x,260,1100,.06,.55,240); return (norm(y)*.62+.6*np.sin(p))*adsr(m,.003,.5,.8,.04,d)
def string(f,d,pick=.13,bright=.62,ring=.9965,rel=.03):
    N=int((d+rel*2)*SR); D=SR/f-.5; k=int(D); fr=D-k; L=max(8,int(SR/f)); e=np.zeros(N); b=lfilter([bright],[1,bright-1],NR.uniform(-1,1,L)); b=b-np.roll(b,max(1,int(pick*L))); e[:L]=norm(b)
    a=np.zeros(k+3); a[0]=1; a[k:k+3]-=ring**(220/f)*np.convolve([.5,.5],[1-fr,fr]); return lfilter([1.],a,e)*adsr(N,.0008,9.,1.,rel,d)
_g={}
def chop(ch,d,up=True,seed=0):
    """a wah guitar chord, strummed"""
    k=(ch,round(d,3),up,seed%3)
    if k not in _g:
        x=np.zeros(int((d+.10)*SR)); 
        for i,n in enumerate(ch if up else ch[::-1]): y=string(hz_(n),d,.2,.8); a=int(.006*i*SR); m=min(len(y),len(x)-a); x[a:a+m]+=y[:m]
        _g[k]=norm(wow(np.tanh(1.6*norm(x)),500 if up else 1900,2100 if up else 600,.09,.28))*env(len(x),.001,.03)[:,0]
    return _g[k]
@memo
def scrape(n,d): x=NR.normal(size=int(.045*SR))*np.exp(-np.arange(int(.045*SR))/SR/.012); return norm(wow(x,700+n*220,1500+n*260,.03,.25))
@memo
def lick(n,d):
    x=string(hz_(n),d+.03,.12,.75)+.4*string(hz_(n)*1.004,d+.03,.2,.6); return norm(filt(np.tanh(2.4*norm(x)),180,4200))*env(len(x),.001,.02)[:,0]
ORC={}
def brass(ch,d,fam=('tbn','horn')):
    """a stab: every note from the nearest recording"""
    k=(ch,round(d,3))
    if k not in ORC:
        D=orch(); m=int((d+.09)*SR); x=np.zeros((m,2))
        for i,n in enumerate(ch):
            W=D[fam[0] if n<60 else fam[1]]; q=min(W,key=lambda z:abs(z-n)); y=shift(load(W[q][sorted(W[q])[-1]][0]),n-q); a=int(np.argmax(np.abs(y).max(1)>.35)); y=y[max(0,a-int(.012*SR)):][:m]; x[:len(y)]+=y*env(len(y),.004,.07)
        ORC[k]=norm(np.tanh(1.5*norm(x)))
    return ORC[k]
def scratch(path,src,g=1.):
    """a record under a hand. path: [(seconds, where the needle is in the sound)]"""
    T=np.array([p[0] for p in path]); Q=np.array([p[1] for p in path]); n=int(T[-1]*SR); t=np.arange(n)/SR; k=int(.012*SR); q=np.convolve(np.pad(np.interp(t,T,Q),(k,k),'edge'),np.hanning(2*k+1)/np.hanning(2*k+1).sum(),'valid')*SR; v=np.abs(np.gradient(q)); i=np.clip(q,0,len(src)-2); j=i.astype(int); y=src[j]*(1-(i-j))+src[j+1]*(i-j); return y*np.clip(v*2.2,0,1)*env(n,.002,.01)[:,0]*g
# ------------------------------------------------------------- the song
E_,A_,B_=(40,(64,67,71,74)),(33,(61,64,67,71)),(35,(63,66,69,71))
CH=[E_,E_,A_,A_,E_,E_,A_,B_, E_,B_]                                                   # one a bar, bar 8 is the drop
SC=[52,55,57,59,62,64,67,69,71,74,76]; MID=5                                           # E minor pentatonic
RT=[(0,.30),(.75,.20),(1.5,.20),(1.75,.22),(2.5,.20),(2.75,.45)]; UPW=[-3,-2,-1,0,1,2]  # it climbs
def riff(turned,lift=0): return [(t,d,SC[MID+(-i if turned else i)]+lift,1. if k in(0,5) else .85) for k,((t,d),i) in enumerate(zip(RT,UPW))]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,40; assert (D,s.first)==(32,0),(D,s.first)
    K=kick(150,52,.15,.7,1.5); r_=norm(load('drums/drum_heavy_kick').mean(1)); m=min(len(K),len(r_)); K[:m]+=.5*r_[:m]; SN=norm(load('drums/drum_snare_hard').mean(1)); s2=snare(205,.12,.8,.6); m=min(len(SN),len(s2)); SN=SN.copy(); SN[:m]+=.5*s2[:m]; SG=norm(load('drums/drum_snare_soft').mean(1))[:int(.10*SR)]*env(int(.10*SR),.001,.05)[:,0]
    HC=load('drums/drum_cymbal_closed').mean(1); HO=load('drums/drum_cymbal_open').mean(1)[:int(.32*SR)]*env(int(.32*SR),.001,.12)[:,0]; CB=load('drums/drum_cowbell').mean(1); T1,T2,T3=[norm(load(f'drums/drum_tom_{q}_hard').mean(1)) for q in ('hi','mid','lo')]
    # the break, frame 0 to the end
    for b in range(0,Z,8):
        s.seq('kick',K,'x.x.......x..x..',b,b+4,1.,duck=True); s.seq('kick',K,'x.x....x..x.....',b+4,b+8,1.,duck=True)
    s.seq('kick',K,'..............x.',D,Z,.8,duck=True)
    s.seq('snare',SN,'....X.......X...',0,Z,1.,.04); s.seq('ghost',SG,'.......x.x.....x',0,Z,.8,.08,swing=.12)
    s.seq('hat',lambda:HC,'x.x.x.x.x.x.x.x.',0,D,.8,.3,swing=.12); s.seq('hat',lambda:HC,'xoxoxoxoxoxoxoxo',D,Z,.85,.3,swing=.12); s.seq('hat',lambda:HO,'..............x.',0,Z,.8,.3)
    s.seq('bell',lambda:CB,'x...x...x...x.x.',D,Z,.8,-.3); s.seq('bell',lambda:CB,'x...x...x...x...',8,16,.25,-.3)
    for i,(r,ch) in enumerate(CH):
        b=4*i; up=b>=D; nx=CH[(i+1)%len(CH)][0]
        s.notes('bass',bass,[(0,.42,r,1.),(.75,.2,r+12,.8),(1.5,.2,r+10,.8),(1.75,.4,r+12,.85),(2.5,.42,r,.95),(3.25,.2,r+7,.8),(3.5,.2,nx+(2 if nx<=r else -2)+0,.75),(3.75,.2,nx-1 if nx>28 else nx+1,.7)],b)
        # wah guitar: scratches on every sixteenth, chords on the off beats
        for q in range(16):
            if q not in (2,6,7,10,14): s.add('scrape',scrape(q%4,.05),b+q/4+(.03 if q%2 else 0),.5 if q%4 else .8,.45)
        for k,(q,d,u) in enumerate(((.5,.12,True),(1.5,.10,True),(1.75,.10,False),(2.5,.12,True),(3.5,.2,True))): s.add('wah',chop(ch,d*BT*1.6,u,k),b+q,.9 if u else .7,.45)
        s.notes('riff',lick,riff(6<=i<8),b,1.,-.25)
        if up: s.notes('riff_down',lick,riff(True,12),b,1.,.25)
        if i in (0,4,5): s.add('stab',brass((52,59,62,67),.16),b+3.5,.7,.15)
        if i in (1,3): s.add('stab',brass((52,59,62,67) if i==1 else (57,61,64,67),.14),b,.55,.15); 
    for q,d,g in ((0,.30,1.),(.75,.12,.8),(1.5,.12,.85),(2.75,.30,.95),(4,.12,.8),(4.75,.12,.8),(5.5,.3,1.)): s.add('stab',brass((52,59,62,67) if q<4 else (59,63,66,69),d),D+q,g,.12)
    s.add('stab',brass((40,52,59,64),.35),D,.9,-.1)
    # one build: a filter opens, the snare rolls, the record winds back into the drop
    SRC=np.r_[norm(brass((64,67,71,74),.5).mean(1)),np.zeros(SR//4)]; SRC=np.r_[SRC,SRC[::-1]]
    for bb,p in ((3.,.5),(19.,.5),(27.,-.5)): s.add('dj',scratch([(0,.05),(.07,.22),(.15,.06),(.22,.24),(.30,.05),(.36,.14),(.42,.05),(.5,.28)],SRC),bb,.8,p*.6)
    s.add('dj',scratch([(0,.05),(.06,.2),(.13,.05),(.19,.2),(.26,.05),(.34,.30),(.45,.05),(.55,.33),(.80,.02),(1.0,.40)],SRC),D-2,1.,.2)
    s.seq('roll',SG,'x.x.x.x.',D-4,D-2,.5,.0); s.seq('roll',SG,'xxxxxxxx',D-2,D,.9,.0); s.seq('roll',T1,'x.',D-1,D-.5,.8,-.3); s.seq('roll',T2,'xx',D-.5,D,.8,.1); s.seq('roll',T1,'x.xx',Z-1,Z-0,.45,-.3)
    s.add('fx',riser(4*BT,300,7000,.5),D-4,.6); s.add('fx',crash(1.1),D,.55); s.add('fx',crash(.7),0,.25)
    return s
LEVEL=dict(kick=-16.5,snare=-18,ghost=-27,hat=-28,bell=-29,bass=-15.5,scrape=-31,wah=-21,riff=-19,riff_down=-21,stab=-20.5,dj=-23,roll=-26,fx=-28)
SPACE=dict(snare=(.10,0),stab=(.12,0),riff=(.10,.08),riff_down=(.10,.08),dj=(.08,.10),wah=(.06,0),fx=(.15,0)); LOW=dict(riff=160,riff_down=250,wah=280,scrape=600,stab=110,dj=220,hat=2500,bell=300,roll=140,fx=300,snare=120,ghost=200)
PUMP=(.16,.11); ROOM=(.45,.6); MUSIC=1.4; FX=.85; MOTOR=.27
# ------------------------------------------------------------- the real sounds on top
def log(f): P=np.load(f'{HERE}/data/{f}.npz')['P']; return P[:,0],P[:,30:34]
o_=4*BT; TK,SM,HF,FS,RT_,AB,MX,ST,DR,LP=[BT*q for q in (4,8,12,16,20,24,27,30,32,38)]
def effects(m):
    S,L,H=log('show'),log('low'),log('h_u3'); ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),150.); g=np.zeros(len(ts)); rate=np.ones(len(ts))
    def seg(a,b,A,f,r,v):
        q=(ts>=a)&(ts<b); u=ts[q]-a; rps[q]=np.stack([np.interp(f(u),A[0],A[1][:,i]) for i in range(4)],1); g[q]=v*np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); rate[q]=r
    if OPENING=='A': seg(1.12,o_,L,lambda u:52.4+u,1,.55); q=(ts>=1.12)&(ts<o_); rps[q]*=np.clip((ts[q]-1.12)/1.0,.08,.62)[:,None]
    if OPENING=='B': seg(0,o_,S,lambda u:65.05+.35*u,.35,1.)
    if OPENING=='C': seg(0,o_,H,lambda u:68.3+u,1,1.)
    if OPENING=='D': seg(.25,o_,L,lambda u:52.4+u,1,.5); q=(ts>=.25)&(ts<o_); rps[q]*=np.clip((ts[q]-.25)/1.6,.08,.55)[:,None]
    seg(TK,SM,L,lambda u:45.42+u,1,.95); seg(SM,HF,L,lambda u:52.5+u,1,.8); seg(HF,FS,L,lambda u:53.+u,1,.8); seg(FS,RT_,H,lambda u:69+u,1,1.); seg(RT_,AB,L,lambda u:55.9+u,1,.85); seg(AB,ST,L,lambda u:53+u,1,.6); seg(ST,DR,S,lambda u:63.6+.35*u,1,.35); seg(DR,LP,S,lambda u:64.19+u,1,1.)
    q=(ts>DR+2.2)&(ts<LP); g[q]*=np.exp(-(ts[q]-DR-2.2)/.35); m.motors(ts,rps,rate,g)
    if OPENING=='A': m.play('hits/cloth2',.05,.35,-.1); m.whoosh(.30,.30,3,-.2,.3); m.play('hits/metallatch',.86,.55,.15,3); m.play('hits/perc_snap2',.88,.4,.15,2); m.whoosh(1.45,.35,2,-.4,.4)
    if OPENING=='B': m.whoosh(.9,.6,-9,-.2,.2); m.whoosh(1.7,.55,-7,.3,-.3); m.play('hits/cloth4',.6,.3,-.2)
    if OPENING=='C': m.whoosh(.15,.5,-3,-.6,.6); m.whoosh(1.40,.65,-2,-.3,.5); m.play('hits/cloth3',1.18,.35,-.1)
    if OPENING=='D': m.play('hits/cloth1',.05,.3); m.whoosh(1.1,.3,1,-.4,.4)
    if OPENING=='E': m.whoosh(.12,.35,2,-.4,.4); m.play('hits/perc_snap',1.07,.35,0,3)
    m.whoosh(TK+.28,.45,-1,-.3,.4); m.play('hits/generic_light_001',TK+.18,.35,.1,-2); m.play('hits/cloth2',TK+.55,.3,-.3)
    m.play('hits/perc_snap',SM+1.02,.40,.1,4); m.play('hits/perc_snap',HF+.25,.40,-.4,4); m.play('hits/perc_snap',HF+.55,.40,.4,-3)
    m.whoosh(FS+.12,.55,-2,-.7,.7); m.whoosh(FS+1.2,.35,0,.6,-.6); m.whoosh(RT_+.45,.40,-1,-.5,.5); m.whoosh(RT_+1.35,.35,0,.5,-.5)
    m.play('hits/perc_snap2',AB+.30,.40,-.3,5); m.play('hits/perc_snap2',AB+.50,.40,.3,7); m.whoosh(MX+.12,.35,1,-.2,.2); m.play('hits/metalclick',MX+1.05,.35,0,2)
    m.play('hits/metalclick',ST+.36,.65,-.25); m.play('hits/metallatch',ST+.48,.45,-.25,2)
    h=DR+1.74; m.whoosh(DR+.75,.45,-6,.1,-.1); m.whoosh(DR+1.45,.6,-8,.2,-.2); m.hit('drone',h,.85,-.1); m.play('hits/punch_heavy_001',h,.45,0,-3); m.play('hits/plate_light_002',h+.02,.5,.1,-3); m.play('hits/generic_light_003',h+.30,.35,-.2); m.play('hits/generic_light_001',h+.47,.2,-.2)
    m.play('hits/cloth3',DR+1.0,.35,-.3); m.play('hits/footstep_concrete_001',DR+1.05,.30,-.3); m.play('hits/footstep_concrete_003',DR+1.28,.30,-.3)
    m.play('hits/metallatch',LP+.30,.5,.15,5); m.whoosh(LP+.72,.30,3,-.2,.3)
