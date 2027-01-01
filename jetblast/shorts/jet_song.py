"""The jumbo jet short. One song, one tempo (150), one drop: the drone hitting the fence at 12.8 s. The same song under all five openings.
FEEL: standing your ground in front of something far too big. STYLE: hard rock.
BAND: two distorted guitars chugging left and right (played here, string by string, through an amp), picked bass (a recording), a live drum kit (recordings), one lead guitar after the drop.
12 bars and a two beat drum fill, E minor. The riff keeps its rhythm all the way, the fill runs into frame 0.
OPENING=A python3 kit.py make jet_song.py out video.mp4"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sound')))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); DUR=20.; DROP=12.8; BEATS=50; V_=os.environ.get('OPENING','A'); NR=np.random.default_rng(15)
# ------------------------------------------------------------- the band
def string(f,d,pick=.13,bright=.7,ring=.9978,rel=.03,vib=0.):
    """one guitar string: a pick stroke running round a delay line, heard by a pickup near the bridge"""
    N=int((d+rel*2)*SR); D=SR/f-.5; k=int(D); fr=D-k; L=max(8,int(SR/f)); e=np.zeros(N); b=lfilter([bright],[1,bright-1],NR.uniform(-1,1,L)); b=b-np.roll(b,max(1,int(pick*L))); e[:L]=b/np.abs(b).max()
    a=np.zeros(k+3); a[0]=1; g=ring**(220/f); a[k:k+3]-=g*np.convolve([.5,.5],[1-fr,fr]); x=lfilter([1.],a,e); q=max(1,int(.11*L)); x=x-.7*np.r_[np.zeros(q),x[:-q]]
    if vib: t=np.arange(N)/SR; p=np.arange(N)+vib*SR/(2*np.pi*5.8)*.0155*np.sin(2*np.pi*5.8*t)*np.clip((t-.12)/.15,0,1); x=np.interp(np.clip(p,0,N-1),np.arange(N),x)
    return x/np.abs(x).max()
def stack(x,drive,lo=95,hi=4600,lvl=1.):
    """a loud amp: tight low end in, two stages of distortion, then a speaker cabinet"""
    x=filt(x,lo,6500); x=x+.8*filt(x,600,1800); x=np.tanh(drive*x+.12)-np.tanh(.12); x=np.tanh(1.8*filt(x,70,7000)); y=filt(x,80,hi,3); return (y+.45*filt(y,1900,3600)-.25*filt(y,350,600))*lvl
_c={}
def memo(f):
    def g(n,d,v=0): k=(f.__name__,n,round(d,3),v); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
hzz=lambda n:440*2**((n-69)/12)
@memo
def power(n,d):
    """root, fifth and octave through the same amp"""
    x=string(hzz(n),d)+.85*string(hzz(n+7)*1.001,d)+.6*string(hzz(n+12)*.9992,d,.17); e=adsr(len(x),.0012,9.,1.,.035,d); return stack(x*.5,11.)*e*.32
@memo
def chug(n,d):
    """the same hand, palm on the strings"""
    d=min(d,.13); x=string(hzz(n),d,.1,.55,.965)+.7*string(hzz(n+7),d,.1,.5,.96); t=np.arange(len(x))/SR; return (stack(x*.55,8.,80,3400)*np.exp(-t/.075)+.35*np.sin(2*np.pi*hzz(n)*t)*np.exp(-t/.05))*adsr(len(x),.001,9.,1.,.02,d)*.36
def sing(n,d):
    x=string(hzz(n),d,.2,.6,.9992,.05,1.)+.5*string(hzz(n)*1.003,d,.3,.5,.9992,.05,1.); t=np.arange(len(x))/SR; x=x*np.exp(np.minimum(t,1.2)/1.1); return stack(x*.6,14.,200,4200)*adsr(len(x),.004,9.,1.,.05,d)*.3
@memo
def bass(n,d):
    x=shift(load('guitar/bass_hard_c'),n-36+.09).mean(1); m=min(len(x),int((d+.05)*SR)); x=filt(x[:m],None,3000); t=np.arange(m)/SR; x=.9*x/np.abs(x).max()+.45*np.sin(2*np.pi*hzz(n)*t)*np.exp(-t/.45)*np.minimum(1,t/.004); return np.tanh(1.9*x)*.6*env(m,.002,.04)[:,0]
one=lambda f:(lambda x:x/np.abs(x).max())(load('drums/'+f).mean(1))
# ------------------------------------------------------------- the song
E_,G_,A_,C_,D_=40,43,45,36,38
CH=[E_,E_,G_,A_, E_,E_,C_,D_, E_,G_,A_,C_, D_]                                                 # one a bar. bar 8 is the drop, the last one is half a bar
PENT=[0,3,5,7,10]                                                                              # E minor pentatonic
def step(r,k):
    """the chord k steps up from r inside the scale"""
    L=[q for q in range(28,70) if (q-40)%12 in PENT]; i=min(range(len(L)),key=lambda j:abs(L[j]-r)); return L[i+k]
CHUG=(0,.5,.75,1.5,1.75,2.5,2.75); OPEN=((1,.45,0),(2,.45,1),(3,.45,2),(3.5,.45,1))             # the riff, the same rhythm in every bar
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,50; assert (D,s.first)==(32,0),(D,s.first)
    k0=one('drum_bass_hard'); K=kick(165,52,.15,.9,1.8); m=min(len(k0),len(K)); K[:m]+=.8*k0[:m]; s0=one('drum_snare_hard'); s1=snare(200,.14,1.,.8); m=min(len(s0),len(s1)); SN=s0.copy(); SN[:m]+=.6*s1[:m]; GH=one('drum_snare_soft')
    T=[one(f'drum_tom_{q}_hard') for q in ('hi','mid','lo')]; HC=one('drum_cymbal_closed'); q=int(.42*SR); HO=one('drum_cymbal_open')[:q]*env(q,.001,.2)[:,0]; q=int(1.3*SR); CR=one('drum_cymbal_hard'); CR=CR[:q]*env(min(q,len(CR)),.001,.6)[:,0]
    # the kit: a driving rock beat from frame 0 to the end, opens up on the drop
    s.seq('kick',K,'x.....x.x.x.....',0,16,1.,duck=True); s.seq('kick',K,'x.x...x.x.x...x.',16,D,1.,duck=True); s.seq('kick',K,'X.xx..x.x.xx..x.',D,48,1.08,duck=True); s.seq('kick',K,'x...x...',48,Z,1.,duck=True)
    s.seq('snare',SN,'....x.......x...',0,48,1.); s.seq('ghost',GH,'.......o.o.....o',0,48,.55,.05)
    s.seq('hat',lambda:HC,'x.x.x.x.x.x.x.x.',0,16,.8,.3); s.seq('hat',lambda:HO,'x...x...x...x...',16,D,.8,.3); s.seq('hat',lambda:HC,'..x...x...x...x.',16,D,.7,.3); s.seq('crash',lambda:CR,'x...x...x...x...',D,48,.55,-.3)
    for i,r in enumerate(CH):
        b=4*i; L=2 if b==48 else 4; up=b>=D; cg=[(q,.2,r,1. if q in(0,2.5) else .8) for q in CHUG if q<L]; op=[(q,d,step(r,k),1.) for q,d,k in OPEN if q<L]
        for p,bus in ((-.75,'gl'),(.75,'gr')):                                                 # played twice, once for each side
            s.notes(bus,lambda n,d:chug(n,d,p),cg,b,.85 if up else 1.,p); s.notes(bus,lambda n,d:power(n,d,p),op,b,1. if i>1 or up else .9,p)
            if up: s.notes(bus+'2',lambda n,d:power(n,d,p),[(0,1.9 if L==4 else .95,r+12,1.)]+([(2,1.9,r+12,.9)] if L==4 else []),b,1.,-p)  # big open chords on top from the drop on
        nx=CH[(i+1)%len(CH)]; f=lambda n:n-12 if n-12>=28 else n
        s.notes('bass',bass,[(q,.45,f(r) if q not in(2,3,3.5) else f(step(r,{2:1,3:2,3.5:1}[q])),1. if q%1==0 else .85) for q in (0,.5,1,1.5,2,2.5,3,3.5) if q<L],b)
    # the lead guitar: two notes of it before the build, the whole tune after the drop
    s.notes('lead0',sing,[(0,1.9,64,.8),(2,1.9,67,.9)],24); s.notes('lead0',sing,[(0,.9,69,.9),(1,.9,71,1.),(2,1.9,74,1.)],28)
    s.notes('lead',sing,[(0,1.45,76),(1.5,.45,74),(2,.95,71),(3,.95,74), (4,1.45,79),(5.5,.45,76),(6,1.95,74), (8,1.45,76),(9.5,.45,79),(10,.95,81),(11,.95,79), (12,2.9,76),(15,.95,74), (16,.95,71),(17,.95,69)],D)
    # one build, one drop
    s.add('fx',riser(8*s.b,300,8500),D-8,.40); s.seq('roll',GH,'x.x.x.x.x.x.x.x.',D-4,D-2,.6,.05); s.seq('roll',SN,'xxxxxxxx',D-2,D,.62,.05); s.seq('tom',T[0],'..x...x.',D-4,D-2,.6,-.4); s.seq('tom',T[1],'x.xx',D-2,D-1,.7,0); s.seq('tom',T[2],'xxxx',D-1,D,.9,.4)
    s.add('fx',crash(1.6),D,.55); s.add('fx',crash(.9),0,.25); s.add('fx',crash(.8),16,.18); s.add('sub',sub808(28,1.1,1.3,1.,1.),D,.8)
    # two beats of drums hand over to the first frame
    s.seq('tom',SN,'xxx.',48,49,.7,-.1); s.seq('tom',T[0],'...x',48,49,.9,-.4); s.seq('tom',T[1],'xx..',49,50,.9,0); s.seq('tom',T[2],'..xx',49,50,1.,.4)
    return s
LEVEL=dict(kick=-17,snare=-18,ghost=-32,hat=-28.5,crash=-26.5,gl=-19,gr=-19,gl2=-23,gr2=-23,bass=-17,lead0=-25,lead=-19.5,roll=-28,tom=-24,fx=-29,sub=-25)
SPACE=dict(snare=(.16,0),tom=(.16,0),lead=(.22,.16),lead0=(.25,.18),crash=(.06,0),fx=(.2,0),gl2=(.1,0),gr2=(.1,0)); LOW=dict(gl=85,gr=85,gl2=160,gr2=160,lead=300,lead0=300,hat=3000,crash=900,ghost=250,fx=300,roll=180,tom=75,snare=120)
PUMP=(.14,.10); ROOM=(.7,.75); MUSIC=1.4; FX=.85; MOTOR=.55
# ------------------------------------------------------------- the real sounds on top, on the picture's own times
BODY=[('r300',48),('r200',72),('r175',96),('lean',72),('slam',72),('wall',48),('r50',48),('over',72)]; OPENING=dict(A='oa',B='ob',C='oc',D='od',E='oe')
FLY=dict(oa=('500000',3.3),r300=('500000',5.7),r200=('503000',4.15),r175=('504009',8.35),lean=('505002',2.72),slam=('505002',5.12),r50=('509086_7',2.05),over=('509086_7',5.6),ob=('509000',1.02),od=('500000',3.3))
# how loud the jet and the wind are in each shot, how loud the drone is
JET=dict(oa=.35,r300=.35,r200=.5,r175=.6,lean=.75,slam=.8,wall=.6,r50=1.,over=.5,ob=1.,od=.9,oc=.8,oe=.7); QUAD=dict(oa=.9,r300=.8,r200=.9,r175=1.,lean=1.,slam=1.,wall=0,r50=1.,over=.9,ob=1.,od=.4,oc=0,oe=.9)
def roar(m,ts,g,w):
    """the jet: a low rumble, the tearing hiss of the blast, and the saw of the fans"""
    r=np.random.default_rng(6); t=np.arange(m.n)/SR; G=np.interp(t,ts,g); W=np.interp(t,ts,w); k=np.arange(0,DUR+1,.11); gu=np.interp(t,k,np.clip(r.normal(1,.16,len(k)),.5,1.5))
    lo=filt(r.normal(size=(m.n,2)),45,230); mi=filt(r.normal(size=(m.n,2)),230,1500); hi=filt(r.normal(size=(m.n,2)),1500,7000); ph=np.cumsum(118*(1+.004*np.sin(2*np.pi*.7*t)))/SR; fan=sum(np.sin(2*np.pi*n*ph+n*n)/n**.55 for n in range(3,26,2))*.05
    x=lo/lo.std()*.085+(mi/mi.std()*.042+hi/hi.std()*.018)*(W*gu)[:,None]+fan[:,None]*.12; m.b['amb'][:m.n]+=x*(G*gu)[:,None]
def effects(m):
    r=np.random.default_rng(5); ts=np.arange(0,DUR,.01); N=len(ts); g=np.zeros(N); j=np.zeros(N); w=np.ones(N); rps=np.full((N,4),300.); st={}; a=0.; Tr=os.environ.get('JB_DATA',os.path.join(HERE,'..','flights','data'))+'/trk/'
    for n,k in [(OPENING[V_],72)]+BODY:
        d=k/30; st[n]=a; q=(ts>=a-1e-6)&(ts<a+d); u=ts[q]-a; e=np.clip(u/.05+(a==0),0,1)*np.clip((d-u)/.05,0,1); g[q]=QUAD[n]*e; j[q]=JET[n]
        if n in FLY:
            A=np.fromfile(Tr+FLY[n][0]+'.f32',np.float32).reshape(-1,25); tt=FLY[n][1]+u; rps[q]=np.stack([np.interp(tt,A[:,1],A[:,17+c]) for c in range(4)],1)/(2*np.pi)
        if n=='slam': h=u>.8; rps[q]=np.where(h[:,None],rps[q].mean()*np.exp(-(u-.8)/1.1)[:,None].clip(0,1),rps[q]); g[q]*=np.where(h,np.exp(-np.maximum(0,u-.8)/.9),1)
        if n=='od': s_=np.clip((u-.35)/1.7,0,1); j[q]=.95-.6*s_; g[q]*=np.clip(s_*1.5-.5,0,1)
        if n=='r300': j[q]=JET['r300']
        a+=d
    assert abs(a-DUR)<.02,a
    j=np.convolve(np.pad(j,6,mode='edge'),np.ones(13)/13,'valid'); b0=np.median(rps); m.motors(ts,np.clip(rps,0,1.9*b0),np.ones(N),g*.12); roar(m,ts,j*1.45,.5+.5*j)
    S=lambda n:st[n]; W=m.whoosh
    for n in ('r200','r175','lean'): W(S(n)+.16,.55,-5,-.3,.3)                                  # the jet slides closer
    W(S('r175')+1.9,.35,1,.4,-.2)                                                               # nearly touches the grass
    # the fence: a hit, then the wire ringing
    t=DROP; m.hit('drone',t,1.,0,-2,.25); m.play('hits/perc_impact2',t,.9,0,-6,send=.25); m.play('hits/metal_heavy_002',t+.004,.6,.1,-4,send=.3)
    for i in range(26): u=.02+1.3*(i/26)**1.5; m.play('hits/'+m.pick('metal_light_00?'),t+u+r.uniform(0,.02),.42*np.exp(-u/.55),r.uniform(-.8,.8),r.uniform(3,10),send=.3)
    for i in range(9): u=.05+.16*i; m.play('hits/metallatch' if i%3==0 else 'hits/'+m.pick('metal_medium_00?'),t+u,.22*np.exp(-u/.7),r.uniform(-.7,.7),r.uniform(2,6),send=.3)
    for i in range(14): m.play('hits/'+m.pick('metal_light_00?'),S('wall')+.05+.108*i,.16,r.uniform(-.9,.9),r.uniform(4,11),send=.3)     # 81 of them shaking in it
    for u,v in ((.0,.5),(.35,.45),(.8,.45),(1.25,.5)): W(S('r50')+u,v,-3+2*u,-.6,.6)
    W(S('over')+.05,.75,-4,-.5,.5); W(S('over')+1.1,.4,-1,.5,-.3); W(DUR-.12,.4,0)
    if 'ob' in st:
        for u in (.3,.9,1.5,2.0): W(u,.5,-3+u,-.6,.6)
    if 'oc' in st: W(1.62,.9,-2,0,.7); m.play('hits/cloth2',1.60,.8,.2,0,send=.2); m.play('hits/cloth4',.5,.35,0,2,send=.1); m.play('hits/cloth1',1.05,.35,0,1,send=.1)
    if 'od' in st: W(.75,.7,-6,0,0); W(1.5,.6,-2,-.4,.4)
    if 'oe' in st:
        for u in (.3,1.1,1.9): W(u,.4,-3,-.5,.5)
