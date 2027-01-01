"""The grabbed drone short. One song, one tempo (128.57), one drop: the bear lets go at 14.93 s. The same song under all five openings.
FEEL: a stand off in the ring, cocky, more and more strain. STYLE: drift phonk.
BAND: distorted four to the floor kick, sliding distorted 808, tuned cowbells with the riff, a chopped dark choir, claps, open hats.
10 bars, F sharp minor. The cowbell riff never changes its rhythm. Before the drop a filter opens on the choir, on the drop the bells get their octave.
python3 kit.py make grab_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os,math; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=14/30; DUR=40*BT; DROP=32*BT; BEATS=40; NR=np.random.default_rng(23); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12)
_c={}
def memo(f):
    def g(*a): k=(f.__name__,)+tuple(round(x,3) if isinstance(x,float) else x for x in a); _c[k]=_c[k] if k in _c else f(*a); return _c[k]
    return g
# ------------------------------------------------------------- the band
@memo
def cow(n,d):
    """a tuned cowbell: two square waves a rough fifth apart, a hard tap, overdriven, with a bit of the recorded one"""
    m=int((d+.22)*SR); t=np.arange(m)/SR; f=hz_(n); sq=lambda q:np.tanh(4*np.sin(2*np.pi*q*t)); x=.62*sq(f)+.50*sq(f*1.4825)+.18*np.sin(2*np.pi*f*2.01*t); e=.62*np.exp(-t/.045)+.38*np.exp(-t/.20); x=filt(np.tanh(1.7*x*e),max(180,f*.8),min(9000,f*9)); c=load('drums/drum_cowbell').mean(1)[:m]; x=norm(x); x[:len(c)]+=.28*norm(c)*np.exp(-np.arange(len(c))/SR/.05); return np.tanh(1.3*x)*env(m,.0008,.05)[:,0]
@memo
def b808(n,d,g):
    """the distorted 808. g: note it slides in from"""
    m=int((d+.05)*SR); t=np.arange(m)/SR; s=g+(n-g)*np.clip(t/.07,0,1); p=2*np.pi*np.cumsum(hz_(s))/SR; x=np.tanh(3.4*(np.sin(p)+.30*np.sin(2*p+.3)))*.8+.35*np.tanh(9*np.sin(p)); return norm(filt(x,28,2600))*adsr(m,.004,.9,.75,.04,d)
FORM=((730,90,1.),(1090,110,.5),(2440,170,.28),(3400,250,.12))
_v={}
def choir(ch,d):
    """dark ah from many detuned voices, through the shapes of a throat"""
    k=(ch,round(d,3))
    if k not in _v:
        m=int((d+.12)*SR); t=np.arange(m)/SR; o=np.zeros((m,2))
        for i,n in enumerate(ch):
            for j in range(4):
                f=hz_(n+NR.uniform(-.13,.13))*(1+.006*np.sin(2*np.pi*(4.6+.5*j)*t+j*1.7)); x=saw(f,NR.uniform()); x=sum(g*filt(x,a-b,a+b) for a,b,g in FORM)+.25*filt(x,None,420); w=.5+.4*(j-1.5)/1.5*(1 if i%2 else -1); o[:,0]+=x*math.sqrt(1-w); o[:,1]+=x*math.sqrt(w)
        o=o+.03*filt(NR.normal(size=(m,2)),1500,6000)*np.abs(o).max(); _v[k]=norm(np.tanh(1.5*norm(o)))*env(m,.018,.09)
    return _v[k]
@memo
def phk(g): x=kick(215,46,.24,.9,3.2); x=np.tanh(2.6*norm(x)); return norm(x)*g
# ------------------------------------------------------------- the song. bars: root of the bass, choir chord, bell notes
Fs,D_,E_,Cs=30,26,28,25
RT=[(0,.40),(.75,.40),(1.5,.40),(2.,.40),(2.75,.40),(3.5,.35)]                         # the riff's rhythm, every bar
R1,R2=(66,66,69,68,66,61),(66,66,71,69,68,64); R3,R4=(66,66,69,68,66,62),(64,64,68,66,65,61)
CH=[(Fs,(54,61,66,69),R1),(Fs,(54,61,66,69),R2),(D_,(50,57,62,66),R3),(Cs,(49,56,61,65),R4)]; SEQ=[0,1,2,3,0,1,2,3,0,3]   # bar 8 is the drop, bar 9 leads home
CHOP=[(0,.55),(1.,.20),(1.5,.20),(2.25,.20),(3.,.45)]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,40; assert (D,s.first)==(32,0),(D,s.first)
    K=phk(1.); HC=load('drums/drum_cymbal_closed').mean(1); HO=load('drums/drum_cymbal_open').mean(1)[:int(.24*SR)]*env(int(.24*SR),.001,.12)[:,0]; SN=norm(load('drums/drum_snare_soft').mean(1))[:int(.10*SR)]*env(int(.10*SR),.001,.05)[:,0]
    s.seq('kick',K,'x...x...x...x...',0,Z,1.,duck=True); s.seq('kick',K,'..............x.',D,Z,.75,duck=True)
    s.seq('clap',lambda:clap(),'....X.......X...',0,Z,1.,.05); s.seq('hat',lambda:HO,'..x...x...x...x.',0,Z,.9,.2); s.seq('hat',lambda:HC,'x.xxx.xxx.xxx.xx',8,Z,.55,-.3); s.seq('hat',lambda:HC,'.x...x...x...x..',D,Z,.5,.35)
    pr=Fs
    for i,q in enumerate(SEQ):
        r,ch,bl=CH[q]; b=4*i; up=b>=D; nx=CH[SEQ[(i+1)%len(SEQ)]][0]
        for t,d,n,g in ((0,.70,r,pr),(.75,.60,r,r),(1.5,.45,r+12,r),(2.,.70,r,r+12),(2.75,.60,r,r),(3.5,.45,nx+(12 if nx<r else 0) if i%2 else r+7,r)): s.add('bass',b808(n,d*BT,g),b+t,1. if t in(0,2.) else .88)
        pr=r
        for k,((t,d),n) in enumerate(zip(RT,bl)):
            s.add('bell',cow(n,d*BT),b+t,1. if t in(0,1.5,2.75) else .82,-.12)
            if up: s.add('bell_up',cow(n+12,d*BT),b+t,1.,.3)
        for t,d in CHOP: s.add('choir',choir(ch,d*BT),b+t,.55 if i<2 else .72 if b<D-8 else .9 if not up else 1.)
        if up: s.add('choir_up',choir(tuple(n+12 for n in ch[1:]),3.4*BT),b,.8)
    # one build, two bars: the choir swells, the snare rolls, a riser
    for j,n in enumerate(((50,57,62,66),(49,56,61,65))): s.add('swell',choir(n,3.95*BT)*np.linspace(.25+.35*j,.6+.4*j,int((3.95*BT+.12)*SR))[:,None],D-8+4*j,1.)
    s.seq('roll',SN,'x...x...x...x...',D-8,D-4,.35,.0); s.seq('roll',SN,'x.x.x.x.',D-4,D-2,.6,.0); s.seq('roll',SN,'xxxxxxxx',D-2,D,.9,.0)
    s.add('fx',riser(6*BT,300,7500,.5),D-6,.7); s.add('fx',crash(1.2),D,.6); s.add('fx',crash(.7),0,.25)
    return s
LEVEL=dict(kick=-14.5,clap=-20.5,hat=-28,bass=-15.5,bell=-18.5,bell_up=-21.5,choir=-23,choir_up=-25,swell=-25,roll=-27,fx=-28)
SPACE=dict(clap=(.12,0),bell=(.10,.10),bell_up=(.12,.12),choir=(.25,0),choir_up=(.3,0),swell=(.3,0),fx=(.15,0)); LOW=dict(bell=260,bell_up=500,choir=180,choir_up=320,swell=220,hat=3000,clap=250,roll=180,fx=300)
PUMP=(.26,.13); ROOM=(.6,.5); MUSIC=1.4; FX=.85; MOTOR=.26
# ------------------------------------------------------------- the real sounds on top
_P=np.load(f'{HERE}/data/fp.npz')['P']; LT,LR=_P[:,0],_P[:,30:34]
LV,TL,SM,WH,MO,LG,DR,LP=[BT*q for q in (4,10,14,20,24,28,32,38)]; GO=64.380
def effects(m):
    ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),150.); g=np.zeros(len(ts)); rate=np.ones(len(ts))
    def seg(a,b,f,r,v):
        q=(ts>=a)&(ts<b); u=ts[q]-a; rps[q]=np.stack([np.interp(f(u),LT,LR[:,i]) for i in range(4)],1); g[q]=v*np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); rate[q]=r
    f,r,v={'A':(lambda u:61.4+u,1,1.),'B':(lambda u:64.36+.42*u,.42,1.),'C':(lambda u:61.55+u,1,1.),'D':(lambda u:57+u,1,.75),'E':(lambda u:59.2+u,1,.75)}[OPENING]; seg(0,LV,f,r,v)
    seg(LV,TL,lambda u:58+u,1,.7); seg(TL,SM,lambda u:60.8+.62*u,1,.9); seg(SM,WH,lambda u:61.57+u,1,1.1); seg(WH,MO,lambda u:63.2+.5*u,1,.9); seg(MO,LG,lambda u:63.2+.5*u,1,1.1); seg(LG,DR,lambda u:62.5+u,1,1.); seg(DR,LP,lambda u:GO-.03+u,1,1.2); seg(LP,DUR,lambda u:np.where(u<.3,59.5+u/.3*1.4,60.9+(u-.3)*.8),1,.9); m.motors(ts,rps,rate,g)
    if OPENING=='A': m.play('hits/creak1',.35,.35,-.1,-3); m.play('hits/creak2',1.15,.4,.1,-3)
    if OPENING=='B': m.whoosh(.05,.55,-7,.3,-.3); m.play('hits/dropleather',.08,.5,.1); m.whoosh(1.0,.6,-6,-.2,.3)
    if OPENING=='C': m.play('hits/creak2',.25,.4,-.1,-3); [m.play('hits/perc_snap2',.2+.23*i,.25,0,2+i) for i in range(7)]
    if OPENING=='D': m.play('hits/dropleather',.93,.45,-.2,3); m.play('hits/dropleather',1.40,.4,-.2,2)
    if OPENING=='E': m.play('hits/cloth2',.65,.3,-.1); m.play('hits/perc_snap',1.22,.25,0,5)
    if OPENING in 'BD': ding(m,.02 if OPENING=='D' else 1.45)
    m.whoosh(LV+.08,.30,2,-.3,.2); m.play('hits/dropleather',LV+.40,.6,0,1); m.play('hits/cloth2',LV+1.5,.3,-.3)
    m.play('hits/dropleather',TL+.35,.45,0,-1); m.whoosh(TL+2*BT,.35,-2,-.5,.5); m.play('hits/creak1',TL+1.2,.4,.1,-3)
    m.play('hits/creak2',SM+.5,.4,-.1,-3); m.play('hits/creak3',SM+1.35,.45,.1,-4); m.play('hits/creak1',SM+2.1,.5,0,-5)
    m.play('hits/perc_snap2',WH+.35,.4,0,2); m.play('hits/perc_snap',WH+1.13,.4,.2,5)
    for j in range(4): m.play('hits/perc_snap2',MO+.30+.12*j,.4,(-.4,-.3,.3,.4)[j],(2,3,7,8)[j])
    m.play('hits/creak3',LG+.2,.45,0,-4); m.play('hits/cloth3',LG+.5,.3)
    h=DR+.65; m.whoosh(DR+.02,.40,-3,-.2,.2); m.play('hits/dropleather',DR+.03,.8,0,-2); m.whoosh(DR+.20,.40,-6,.1,.5); m.hit('soft',h,.8,.35) if 0 else m.play('hits/soft_heavy_001',h,.9,.35,-4); m.play('hits/punch_heavy_001',h,.5,.35,-4); m.play('hits/wood_heavy_001',h+.01,.45,.35,-6)
    m.whoosh(DR+1.0,.70,-4,-.3,.7); m.whoosh(DR+1.95,.60,-5,.6,-.4); ding(m,DR+1.4)
    m.whoosh(LP+.05,.28,2,-.4,.2); m.play('hits/dropleather',LP+.27,.65,0,1)
def ding(m,t):
    """the ring's bell"""
    for k in (0,.17): m.play('hits/metal_light_002',t+k,.35,-.35,5); m.play('hits/glass_light_001',t+k,.18,-.35,-5)
