"""The off and on again short. One song, one tempo (120), one drop: the drone landing in the cake at 12.0 s. The same song under all five openings.
FEEL: a birthday party outside that's getting out of hand. STYLE: soca, road march.
BAND: steel pans (tenor pan riff, second pans strumming the off beats), four on the floor kick, the soca snare on 3-3-2, iron and shaker, round bass, a referee whistle on the drop.
9 bars, C major. The pan riff falls down the chord all the way. On the drop a second pan climbs against it, and the last bar leads back to frame 0.
python3 kit.py make restart_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit'))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=.5; DUR=36*BT; DROP=24*BT; BEATS=36; NR=np.random.default_rng(118); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12)
_c={}
def memo(f):
    def g(n,d): k=(f.__name__,n,round(d,3)); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
@memo
def pan(n,d):
    """a tenor pan: a dent of steel under a rubber stick. the octave rings up just after the note, the bright ones die first"""
    m=int((d+.35)*SR); t=np.arange(m)/SR; f=hz_(n)*(1+.006*np.exp(-t/.018)); ph=2*np.pi*np.cumsum(f)/SR; x=np.zeros(m)
    for k,a,up,dec in ((1,1.,.002,.55),(2.003,.62,.016,.34),(3.01,.30,.010,.20),(4.02,.22,.006,.13),(5.4,.09,.002,.07),(6.8,.07,.001,.045)):
        if f[-1]*k<12000: x+=a*(1-np.exp(-t/up))*np.exp(-t/dec)*np.sin(k*ph+.5*k)*(1+.10*np.sin(2*np.pi*(5.2+.7*k)*t))
    s=filt(NR.normal(size=m),700,4200)*np.exp(-t/.004); return norm(x+.35*norm(s)*np.exp(-t/.006))*env(m,.0008,.05)[:,0]*np.where(t>d+.05,np.exp(-(t-d-.05)/.09),1)
@memo
def tenor(n,d): a=pan(n,d); b=pan(n+.05,d); return np.stack([a+.35*b,.35*a+b],1)/1.35
@memo
def second(n,d): return filt(pan(n,d),200,3600)
@memo
def bass(n,d):
    f=hz_(n); m=int((d+.05)*SR); t=np.arange(m)/SR; p=2*np.pi*f*t; x=np.sin(p)+.42*np.sin(2*p+.3)*np.exp(-t/.16)+.20*np.sin(3*p)*np.exp(-t/.09)+.10*np.sin(5*p)*np.exp(-t/.04); return np.tanh(1.5*x)*adsr(m,.004,.35,.72,.04,d)
def whistle(d,bend=0.):
    """a pea whistle: two pipes a little apart, the pea chopping them"""
    m=int(d*SR); t=np.arange(m)/SR; w=.5+.5*np.sin(2*np.pi*(38*t+1.2*np.sin(2*np.pi*4*t))); f=(1+bend*t/d)*(1-.03*np.exp(-t/.02)); x=sum(np.sin(2*np.pi*np.cumsum(f*q)/SR)*a for q,a in ((2510,1.),(2790,.8),(5030,.12)))*(.35+.65*w)+.10*filt(NR.normal(size=m),2000,7000); return norm(x)*env(m,.008,.03)[:,0]
def iron(hi):
    """a brake drum with a rod"""
    m=int(.16*SR); t=np.arange(m)/SR; F=(1210,2333,3480,5170,7420) if hi else (870,1690,2720,4310,6050); return norm(sum(a*np.sin(2*np.pi*f*t+i)*np.exp(-t/q) for i,(f,a,q) in enumerate(zip(F,(1,.8,.6,.5,.35),(.05,.035,.03,.02,.012)))))
def shake(d): m=int(.07*SR); t=np.arange(m)/SR; return filt(NR.normal(size=m),5200,13000)*np.minimum(1,t/.012)*np.exp(-t/d)*.5
# ------------------------------------------------------------- the song
C_,F_,G_,Am=(36,(60,64,67),72),(41,(60,65,69),72),(43,(59,62,67),71),(33,(60,64,69),72)
CH=[C_,F_,C_,G_,Am,F_, C_,F_,G_]                                                       # one a bar. bar 6 is the drop
SC=[55,57,60,62,64,67,69,72,74,76,79,81,84,86,88,91]                                     # C major pentatonic, the pans' scale
RT=[(0,.45),(.75,.3),(1.5,.3),(2,.3),(2.5,.45),(3.25,.6)]; DN=[5,4,3,4,2,1]; UPW=[0,1,2,1,3,4]
TOP={36:9,41:9,43:8,33:9}                                                                # where the riff starts on each chord, so that it falls through it
def fit(n,ch,strong):
    """on the strong beats the riff takes the nearest note of the chord"""
    if not strong: return n
    c=[q+12*o for q in ch for o in range(-1,4)]; return min(c,key=lambda q:(abs(q-n),q))
def riff(ch,top,W,lift=0): return [(t,d,fit(SC[top-5+w],ch,k in(0,2,5))+lift,1. if k in(0,4) else .84) for k,((t,d),w) in enumerate(zip(RT,W))]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(24,0),(D,s.first)
    K=kick(155,50,.16,.6,1.5); SN=norm(load('drums/drum_snare_hard').mean(1))[:int(.22*SR)]*env(int(.22*SR),.001,.08)[:,0]; s2=snare(235,.09,1.,.45); m=min(len(SN),len(s2)); SN[:m]+=.6*s2[:m]; SG=norm(load('drums/drum_snare_soft').mean(1))[:int(.10*SR)]*env(int(.10*SR),.001,.05)[:,0]
    T1,T2,T3=[norm(load(f'drums/drum_tom_{q}_hard').mean(1)) for q in ('hi','mid','lo')]; HO=load('drums/drum_cymbal_open').mean(1)[:int(.20*SR)]*env(int(.20*SR),.001,.08)[:,0]; I1,I2=iron(True),iron(False)
    # the drums, frame 0 to the end
    s.seq('kick',K,'x...x...x...x...',0,D,.88,duck=True); s.seq('kick',K,'x...x...x...x...',D,Z,1.05,duck=True); s.add('deep',load('drums/drum_bass_hard'),D,1.)
    s.seq('snare',SN,'...x..X....x..X.',0,Z,1.,.05); s.seq('ghost',SG,'.x...x..x....x.x',0,Z,.8,.08)
    s.seq('hat',lambda:HO,'..x...x...x...x.',0,D,.55,.30); s.seq('hat',lambda:HO,'..x...x...x...x.',D,Z,.9,.30); s.seq('shake',lambda:shake(.022),'xoxoxoxo',0,Z,.8,-.35)
    s.seq('iron',I1,'x..x..x...x.x...',8,Z,.8,-.45); s.seq('iron',I2,'..x..x..x....x.x',D,Z,.7,.45)
    for i,(r,ch,_) in enumerate(CH):
        b=4*i; up=b>=D; gr=1. if up else (.62,.66,.72,.78,.84,.90)[i]; nx=CH[(i+1)%len(CH)][0]
        s.notes('bass',bass,[(0,.62,r,1.),(.75,.55,r+12 if r<41 else r,.85),(1.5,.42,r+7 if r<41 else r-5,.9),(2.,.62,r,.95),(2.75,.55,r+7 if r<41 else r-5,.85),(3.5,.42,nx+(2 if nx<=r else -1),.8)],b,.55+.45*gr)
        # the second pans strum the off beats, up and down
        for k,(q,d,g) in enumerate(((.5,.16,1.),(.75,.10,.6),(1.5,.16,1.),(2.5,.16,1.),(2.75,.10,.6),(3.5,.16,1.),(3.75,.10,.7))):
            for j,n in enumerate(ch if k%2==0 else ch[::-1]): s.add('strum',second(n,d),b+q+.012*j,g*.9*gr,.4-.25*j)
        L=riff(ch,TOP[r],DN); s.notes('riff',tenor,L,b,.5+.5*gr,-.12)
        if up: s.notes('climb',tenor,riff(ch,TOP[r]-1,UPW,12),b,1.,.35)                      # the second pan goes up while the first falls
        elif i in (2,3,4): s.notes('climb',tenor,[(q,d,n,.45*v) for q,d,n,v in L],b,1.,.35)
    # one build, two bars: a pan roll and a snare roll getting louder, a lift, the toms, then the drop
    for q in range(16): s.add('rollp',pan((67,71)[q%2]+(12 if q>=8 else 0),.10),D-4+q/4,.25+.75*q/15,-.3+.6*(q%2))
    s.seq('roll',SG,'x.x.x.x.x.x.x.x.',D-8,D-4,.30); s.seq('roll',SG,'xxxxxxxx',D-4,D-2,.55); s.seq('roll',SG,'xxxxxxxx',D-2,D,.95)
    for q,T in ((-1,T1),(-.75,T1),(-.5,T2),(-.25,T3)): s.add('toms',T,D+q,.8,.3*(q+.5))
    s.add('fx',riser(8*BT,300,7000,.5),D-8,.5); s.add('fx',crash(1.2),D,.6); s.add('fx',crash(.7),0,.22)
    for b in (D,D+4,D+8):
        for q,d in ((1.,.10),(1.5,.10),(2.,.30)): s.add('whistle',whistle(d*BT*1.7,.03),b+q,.9 if b==D else .6,.25)
    for q,T in ((-1,T1),(-.5,T2),(-.25,T2)): s.add('toms',T,Z+q,.5,.2)                         # and the last bar tips over into frame 0
    return s
LEVEL=dict(deep=-30,kick=-16.5,snare=-19,ghost=-28,hat=-28,shake=-31,iron=-29,bass=-15.5,strum=-21.5,riff=-17.5,climb=-20.5,rollp=-26,roll=-29,toms=-25,fx=-29,whistle=-28)
SPACE=dict(riff=(.14,.10),climb=(.16,.12),strum=(.12,0),snare=(.08,0),whistle=(.15,.10),fx=(.15,0),iron=(.06,0)); LOW=dict(riff=220,climb=300,strum=220,iron=600,shake=3000,hat=2500,snare=140,ghost=220,roll=180,rollp=300,whistle=900,fx=300,toms=70)
PUMP=(.14,.11); ROOM=(.5,.7); MUSIC=1.4; FX=.85; MOTOR=.25
# ------------------------------------------------------------- the real sounds on top
def log(f): z=np.load(f'{HERE}/data/{f}.npz'); P=z['P']; return P[:,0]-float(z['on']),P[:,8:12]
FI,FO,UP,CL,SP,WK,BR,LP=[BT*q for q in (4,10,14,17,22,27,31,34)]; HIT=SP+1.0
def effects(m):
    A5,A4,OK,NO=log('d50'),log('d40'),log('d35'),log('d34'); ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),1.); g=np.zeros(len(ts)); rate=np.ones(len(ts)); air=np.zeros(len(ts))
    def seg(a,b,L,f,v,r=1.,w=0.):
        """a shot: the log's motors at the film's time, and the air rushing by (w)"""
        q=(ts>=a)&(ts<b); u=ts[q]-a; T=f(u); rps[q]=np.stack([np.interp(T,L[0],L[1][:,i]) for i in range(4)],1); e=np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); g[q]=v*e; rate[q]=r; air[q]=(w(u) if callable(w) else w)*e
    if OPENING=='A': seg(0,FI,A5,lambda u:-2.25+.9*u,.6,1.,1.)
    if OPENING=='C': seg(0,FI,A5,lambda u:-2.3+.9*u,.6,1.,1.1)
    seg(FI,FO,A5,lambda u:-.42+u,1.,1.,lambda u:np.interp(u,[0,1.4,2.6],[1.,.9,.0])); seg(FO,UP,A4,lambda u:.72+u,.9,1.,lambda u:np.interp(u,[0,1.8],[.9,0]))
    seg(UP,CL,OK,lambda u:-.10+u,.9,1.,1.); clt=lambda u:np.where(u<.7,1.4+u,2.1+(u-.7)*.5); seg(CL,SP,OK,clt,.9,1.); q=(ts>=CL)&(ts<SP); u=ts[q]-CL; rate[q]=np.where(u<.7,1.,.5); g[q]*=np.interp(u,[0,.6,1.,2.,2.5],[.25,.6,1.,1.,.8]); air[q]=np.interp(u,[0,.6,1.2],[.3,.6,0])
    z=np.load(f'{HERE}/data/d34.npz')['P']; w=(NO[0]>0)&(NO[0]<4); h=NO[0][np.flatnonzero(w)[z[w,3].argmax()]]          # when it lands
    seg(SP,HIT+.36,NO,lambda u:h-1.0+u,1.); q=(ts>=SP)&(ts<HIT); g[q]*=np.interp(ts[q]-SP,[0,1.],[.2,1.]); air[q]=np.interp(ts[q]-SP,[0,1.],[.3,.9]); q=(ts>=HIT)&(ts<HIT+.36); rps[q]*=np.clip(1-(ts[q]-HIT)/.35,0,1)[:,None]**1.5
    seg(WK,BR,A5,lambda u:-.45+.85*u,1.1,.85,.9); seg(BR,LP,A4,lambda u:1.12+u,1.,1.,lambda u:np.interp(u,[0,1.3],[.8,0]))
    m.motors(ts,rps,rate,g); m.wind(ts,air*1.5)
    P=lambda n,t,v=.4,p=0.,s=0.,**k: m.play('hits/'+n,t,v,p,s,**k)
    if OPENING=='A': P('metallatch',.03,.55,0,4); m.whoosh(.35,.45,-6,-.3,.3); m.whoosh(1.5,.45,-5,.3,-.3)
    if OPENING=='B': P('soft_heavy_000',.03,.5,0,-3); P('glass_light_001',.22,.18,.3,3); P('cloth2',.95,.35,-.1); P('generic_light_001',1.5,.22,.2,-3)
    if OPENING=='C': m.whoosh(.2,.55,-4,.2,.8); m.whoosh(.9,.5,-3,.2,.8); m.whoosh(1.6,.5,-2,.2,.8)
    if OPENING=='D': P('cloth1',.05,.3); P('metalclick',.60,.75,0,-1); P('metallatch',.66,.55,0,3); m.whoosh(1.05,.35,1,-.3,.4)
    if OPENING=='E': P('cloth2',.05,.3,-.1); P('cloth3',.7,.25,.1); m.whoosh(1.06,.40,-5,-.4,.3)
    P('metalclick',FI+.42,.7,.1,1); m.whoosh(FI+.12,.40,-4,.2,.9); m.whoosh(FI+.95,.40,-5,.2,.9); P('metalclick',FO+.10,.4,.1,1); m.whoosh(FO+.15,.35,-6,-.4,.3); P('metalclick',UP+.10,.7,.1,1); m.whoosh(UP+1.2,.40,-4,-.3,.3)
    P('cloth2',CL+.25,.3,-.2); m.whoosh(CL+.95,.60,-8,.1,-.1); m.whoosh(CL+1.15,.40,2,-.3,.3); P('generic_light_002',CL+1.75,.35,.1,5); P('cloth3',CL+1.9,.35,-.2)
    P('metalclick',SP+.03,.4,.1,1); m.whoosh(SP+.72,.6,-6,.1,-.1)
    # the cake: wet and heavy, a cracked plate, the drone in it, then lumps landing
    m.hit('drone',HIT,.8,.05); P('punch_heavy_001',HIT,.75,0,-4); P('soft_heavy_000',HIT,.95,0,-2); P('soft_heavy_002',HIT+.012,.8,-.2,1); P('plate_heavy_001',HIT+.02,.35,.2,-1); P('dropleather',HIT+.01,.6,0,-3)
    for i,(t,p) in enumerate(((.42,-.5),(.55,.4),(.66,-.2),(.80,.5),(.98,-.4),(1.16,.2))): P(m.pick('soft_medium_00?'),HIT+t,.42-.05*i,p,2+i)
    P('cloth4',HIT+.9,.3,-.2)
    P('metalclick',WK+.45/.85,.7,-.2,1); m.whoosh(BR+.2,.35,-3,.2,.8); P('cloth1',LP+.1,.3); P('metalclick',LP+.60,.75,0,-1); P('metallatch',LP+.66,.5,0,3)
