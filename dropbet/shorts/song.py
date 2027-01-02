"""The which drone lands first short. One song, one tempo (120), one drop: the hovering drone touching down at 14.0 s. The same song under all five openings.
FEEL: high noon, two fighters, everybody holding their breath and grinning about it. STYLE: spaghetti western.
BAND: a man whistling, a low twangy electric guitar, galloping drums with a snare march, tubular bells, a jaw harp, gut strings strummed fast, men shouting hup, recorded horns on the drop.
10 bars, A minor, own tune. The guitar riff keeps its rhythm all the way, the whistle sits on top, the last bar leads back to frame 0.
python3 kit.py make song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit'))
from dronesound import *; from synth import *; from kit import track; from scipy.signal import lfilter
import dronesound as DS
HERE=os.path.dirname(os.path.abspath(__file__)); BT=.5; BEATS=40; DUR=BEATS*BT; DROP=28*BT; NR=np.random.default_rng(1966); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12)
_c={}
def memo(f):
    def g(n,d,*a): k=(f.__name__,n,round(d,3),a); _c[k]=_c[k] if k in _c else f(n,d,*a); return _c[k]
    return g
def string(f,m,dec,bright,pick,seed):
    """a plucked string: a pick's noise going round a loop that loses its top. pick: where along the string it's hit"""
    P=SR/f; N=int(P-.5); fr=P-.5-N; c=(1-fr)/(1+fr); r=np.random.default_rng(seed); e=filt(r.uniform(-1,1,N+64),None,bright)[32:32+N]; e-=np.roll(e,int(N*pick)); x=np.zeros(m); x[:N]=e; g=10**(-3/(f*dec))
    # y[n]=x[n]+g*allpass(avg(y))[n-N]: the loop written out as one filter
    b=np.array([1.,c]); a=np.zeros(N+3); a[0]+=1; a[1]+=c; a[N]-=g*.5*c; a[N+1]-=g*.5*(1+c); a[N+2]-=g*.5; return lfilter(b,a,x)
@memo
def twang(n,d):
    """the low electric guitar: picked at the bridge, the arm pushed down a hair at the start, a wobbling amp"""
    m=int((d+.30)*SR); t=np.arange(m)/SR; x=string(hz_(n),m,2.6,5200,.11,int(n*7)); u=np.cumsum(1-.012*np.exp(-t/.05)); x=np.interp(u,np.arange(m),x); x=np.tanh(2.2*norm(x))+.35*filt(x/np.abs(x).max(),1500,4200); return norm(x*(1-.28*(.5+.5*np.sin(2*np.pi*6.1*t))))*env(m,.0008,.06)[:,0]*np.where(t>d,np.exp(-(t-d)/.07),1)
@memo
def gut(n,d): m=int((d+.12)*SR); t=np.arange(m)/SR; x=string(hz_(n),m,.9,3600,.22,int(n*11)); return norm(filt(x,150,6000))*env(m,.0006,.04)[:,0]*np.where(t>d,np.exp(-(t-d)/.03),1)
@memo
def bass(n,d): m=int((d+.08)*SR); t=np.arange(m)/SR; f=hz_(n); x=norm(string(f,m,1.6,1500,.3,int(n)))+.7*np.sin(2*np.pi*f*t)*np.exp(-t/.5); return np.tanh(1.3*x)*adsr(m,.002,.4,.7,.05,d)
def whistle(f0,f1,d,vib=1.,end=False):
    """lips and breath: a nearly pure tone that slides in from the last note, a wobble that comes late"""
    m=int((d+.10)*SR); t=np.arange(m)/SR; g=np.clip(t/.055,0,1); g=g*g*(3-2*g); f=f0*(f1/f0)**g*(1+.010*vib*np.clip((t-.22)/.25,0,1)*np.sin(2*np.pi*5.6*t))*(1-.012*np.exp(-t/.03)); ph=2*np.pi*np.cumsum(f)/SR; x=np.sin(ph)+.05*np.sin(2*ph)+.018*np.sin(3*ph)
    nz=filt(NR.normal(size=m),900,5200); nz=nz/nz.std(); x=x*(1+.05*filt(NR.normal(size=m),None,24)*18)+.030*nz*(1+2.2*np.exp(-t/.03)); e=np.minimum(1,t/.028)*np.where(t>d,np.exp(-(t-d)/.030),1)*(.86+.14*np.exp(-t/.12)); return x*e
def tubular(n,d=2.6):
    m=int(d*SR); t=np.arange(m)/SR; f=hz_(n); x=sum(a*np.sin(2*np.pi*f*k*t+i)*np.exp(-t/q) for i,(k,a,q) in enumerate(((.5,.25,1.6),(1.,.8,1.5),(1.506,.55,1.1),(2.02,1.,.95),(2.66,.45,.6),(3.01,.42,.5),(4.17,.30,.3),(5.43,.18,.18),(6.8,.10,.10)))); return norm(x+.5*filt(NR.normal(size=m),2500,7000)*np.exp(-t/.004))*env(m,.0008,.3)[:,0]
def boing(n,d=.45,up=True):
    """a jaw harp: one low reed, the mouth opening over it"""
    m=int(d*SR); t=np.arange(m)/SR; f=hz_(n); x=saw(np.full(m,f)); v=t/d; fc=500+2300*(v if up else 1-v)**1.2; y=np.zeros(m); F=np.geomspace(350,3400,10); k=np.interp(np.log(fc),np.log(F),np.arange(10))
    for i,q in enumerate(F): y+=filt(x,q*.86,q*1.16)*np.maximum(0,1-np.abs(k-i))
    return norm(y+.12*filt(x,None,300))*np.exp(-t/(.35*d))*env(m,.002,.05)[:,0]
def hup(n,d=.22):
    """six men, one syllable"""
    m=int((d+.10)*SR); t=np.arange(m)/SR; o=np.zeros((m,2))
    for i in range(7):
        r=np.random.default_rng(50+i); f=hz_(n+(-12 if i%3==0 else 0))*(1+r.normal(0,.008))*(1+.10*np.exp(-t/.03)-.05*t/d); x=saw(f,r.random())+.10*r.normal(size=m); y=sum(g*filt(x,c*.88,c*1.12) for c,g in ((620+30*r.normal(),1.),(1080+50*r.normal(),.75),(2450+90*r.normal(),.30),(3300,.14))); s=int(r.uniform(0,.018)*SR); y=np.r_[np.zeros(s),y][:m]; o+=pan2(y/y.std(),r.uniform(-.7,.7))
    o+=.5*filt(NR.normal(size=(m,2)),700,2600)*np.exp(-t/.02)[:,None]; e=np.minimum(1,t/.012)*np.where(t>d,np.exp(-(t-d)/.03),1); return norm(o*e[:,None])
def whip():
    m=int(.35*SR); t=np.arange(m)/SR; n=NR.normal(size=m); a=.16; w=sweep(n,np.interp(t,[0,a],[500,5200]),typ='low')*np.where(t<a,(t/a)**3,0)*.35; c=filt(n,1400,11000)*np.where(t>=a,np.exp(-(t-a)/.012),0)*1.3; return norm(w+c)
# ------------------------------------------------------------- the song
Am,F_,G_,C_,E_=(45,(57,60,64,69)),(41,(57,60,65,69)),(43,(55,59,62,67)),(48,(55,60,64,67)),(40,(56,59,64,68))
CH=[(Am,Am),(F_,F_),(G_,G_),(Am,Am),(C_,C_),(F_,F_),(E_,E_), (Am,Am),(F_,G_),(E_,E_)]                   # two halves a bar. bar 7 is the drop
# the guitar: one rhythm all the way, steps over the chord's root
GR=[(0,.70,0),(.75,.22,0),(1.,.45,7),(1.5,.45,12),(2.,.70,0),(2.75,.22,0),(3.,.45,7),(3.5,.45,3)]
def third(c): return min((q-c[0])%12 for q in c[1] if (q-c[0])%12 in(3,4))
# the whistle: beat, length, note
WH=[(0,1.5,76),(1.5,.5,72),(2,1.,69),(3,.5,71),(3.5,.5,72), (4,1.75,77),(6,.5,76),(6.5,.5,74),(7,1.,72), (8,1.5,74),(9.5,.5,76),(10,1.,77),(11,1.,74), (12,2.6,76),
    (16,1.5,79),(17.5,.5,76),(18,1.,72),(19,1.,74), (20,1.75,77),(22,1.,81),(23,1.,77), (24,1.75,80),(26,1.9,83),
    (28,1.5,84),(29.5,.5,83),(30,1.,81),(31,1.,76), (32,1.,77),(33,1.,81),(34,1.,79),(35,1.,83), (36,1.5,83),(37.5,.5,80),(38,1.,77),(39,.9,74)]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(28,0),(D,s.first)
    K=kick(120,52,.18,.35,1.3); TL,TM,TH=[norm(load(f'drums/drum_tom_{q}_hard').mean(1)) for q in ('lo','mid','hi')]; SN=norm(load('drums/drum_snare_hard').mean(1))[:int(.20*SR)]*env(int(.20*SR),.001,.08)[:,0]; SG=norm(load('drums/drum_snare_soft').mean(1))[:int(.10*SR)]*env(int(.10*SR),.001,.05)[:,0]
    hoof=lambda st:(lambda x:x*env(len(x),.0005,.03)[:,0])(norm(shift(load('hits/wood_medium_00%d'%s.r.integers(5)),st).mean(1))[:int(.09*SR)]); tam=lambda:hat(.045,5200)
    # the gallop, frame 0 to the end
    s.seq('kick',K,'X...x...X...x...',0,Z,.95,duck=True); s.seq('kick',K,'......x.......x.',D,Z,.8,duck=True)
    s.seq('gallop',SG,'x.xxx.xxx.xxx.xx',0,Z,.80,.10); s.seq('snare',SN,'....x.......x...',0,D,.75,.05); s.seq('snare',SN,'....X..x....X.xx',D,Z,1.,.05)
    s.seq('hoof',lambda:hoof(5),'x.xx..x.x.xx..x.',0,Z,.8,-.45); s.seq('hoof',lambda:hoof(1),'....x.xx....x.xx',0,Z,.75,.45); s.seq('tam',tam,'..x...x...x...x.',8,D,.6,.35); s.seq('tam',tam,'x.xxx.xxx.xxx.xx',D,Z,.8,.35)
    for i,hv in enumerate(CH):
        b=4*i; up=b>=D; gr=1. if up else (.66,.68,.74,.78,.84,.90,.96)[i]; nx=CH[(i+1)%len(CH)][0][0]
        for t,d,w in GR:
            c=hv[t>=2]; r=c[0]; n=r+(third(c) if w==3 else w); n=n+12 if n<45 else n; s.add('guitar',twang(n,d*BT),b+t,(1. if t in(0,2) else .78)*(.72+.28*gr),-.10)
            if up: s.add('guitar2',twang(n+12,d*BT),b+t,.9 if t in(0,2) else .7,.30)
        for t,d,w,g in ((0,.9,0,1.),(1.,.45,7,.8),(1.5,.45,12,.7),(2,.9,0,.95),(3,.45,7,.8),(3.5,.42,None,.85)):
            c=hv[t>=2]; r=c[0]-12 if c[0]>=45 else c[0]; n=(nx-12 if nx>=45 else nx)+2 if w is None else r+w; s.add('bass',bass(n+(0 if n>=33 else 12),d*BT),b+t,g*(.7+.3*gr))
        # gut strings: the gallop again, strummed, louder towards the drop
        if i>=2:
            for q in np.arange(0,4,.25):
                k=int(q*4)%4
                if k==1: continue
                c=hv[int(q>=2)][1]; 
                for j,n in enumerate(c if k!=3 else c[::-1]): s.add('strum',gut(n,.13),b+q+.018*j,(.95 if k==0 else .6)*gr,.5-.1*j)
        # bells on the bar line
        if i in (0,2,4,6) or up: s.add('bell',tubular(hv[0][0]+12 if hv[0][0]<45 else hv[0][0]+12),b,1. if up else .55+.06*i,-.25)
        if up: s.add('bell',tubular(hv[1][0]+19),b+2,.6,.25)
        s.add('jaw',boing(33 if hv[0][0] in(45,41) else hv[0][0]-7,.42,i%2==0),b+1.5,.9 if i in(0,1,3,7,9) else .5,.35)
        # a soft bed of horns from bar 4 on, the drop has the loud ones
    f=hz_(WH[-1][2])
    for b,d,n in WH: L=whistle(f,hz_(n),d*BT*.96,1. if d>=1 else .2); s.add('whistle',L,b,1.,.06); f=hz_(n)
    # the drop: recorded horns take the tune an octave down, men shout on the off beats
    M=Mix(DUR+2,seed=3)
    for b,d,n in WH:
        if b>=D: inst(M,'horn',n-12,(b)*BT,d*BT*.92,1.,-.2,True,.012,.07,0,0); inst(M,'horn',n-19 if n-19 in(57,60,64,65,67,59,62,56,55) else n-24,b*BT,d*BT*.92,.7,.3,True,.012,.07,0,0)
    for i,hv in list(enumerate(CH))[4:7]:
        for n in hv[0][1][:3]: inst(M,'horn',n-(0 if n<60 else 12),4*i*BT,4*BT*.97,.5+.15*(i-4),.1*(n-58),False,.25,.15,0,0)
    h=M.b['music']; B=s.B('horns'); k=min(len(h),len(B)); B[:k]+=h[:k]
    for b in (D,D+4,D+8):
        for q,n,g in ((1,57,1.),(1.75,57,.7),(3,57,1.)): s.add('hup',hup(n+(0 if b!=D+4 or q<2 else 2)),b+q,g,0)
    for b in (12,20): s.add('hup',hup(57),b+3,.55); s.add('hup',hup(57),b+3.5,.55)                        # hinted at before
    # one build, a bar and a half: a snare roll and a tremolo guitar going up, toms, the whip, then the drop
    s.seq('roll',SG,'xxxxxxxx',D-6,D-4,.30); s.seq('roll',SG,'xxxxxxxxxxxxxxxx',D-4,D-2,.50,div=8); s.seq('roll',SG,'xxxxxxxxxxxxxxxx',D-2,D,.90,div=8)
    for q in range(32): s.add('trem',twang((52,52,56,56,59,59,64,64)[q//4],.05),D-4+q/8,.35+.65*q/31,.2)
    for q,T in ((-1,TH),(-.75,TH),(-.5,TM),(-.25,TL)): s.add('toms',T,D+q,.9,.3*(q+.5))
    s.add('fx',riser(6*BT,300,6000,.4),D-6,.4); s.add('fx',crash(1.4),D,.7); s.add('fx',crash(.7),0,.20); s.add('deep',load('drums/drum_bass_hard'),D,1.)
    w=whip(); s.add('whip',w,0,.9,.3,t=D*BT-.16); s.add('whip',w,0,.45,-.4,t=(D+4)*BT-.16); s.add('whip',w,0,.45,.4,t=(D+8)*BT-.16)
    for q,T in ((-1,TH),(-.5,TM),(-.25,TL)): s.add('toms',T,Z+q,.5,.2)                                    # the last bar tips over into frame 0
    return s
LEVEL=dict(deep=-29,kick=-18.5,gallop=-26,snare=-21.5,hoof=-27,tam=-31,guitar=-17,guitar2=-21,bass=-18,strum=-24.5,bell=-24,jaw=-28,whistle=-18,horns=-20.5,hup=-24.5,roll=-28,trem=-27,toms=-25,fx=-30,whip=-29)
SPACE=dict(whistle=(.38,.14),guitar=(.20,.06),guitar2=(.22,.06),bell=(.40,0),horns=(.28,0),hup=(.30,0),snare=(.16,0),strum=(.10,0),whip=(.35,0),jaw=(.12,0),trem=(.25,0),fx=(.15,0)); LOW=dict(whistle=500,guitar=85,guitar2=180,strum=200,hoof=300,tam=3000,snare=140,gallop=200,roll=180,bell=150,horns=130,hup=180,jaw=90,trem=160,whip=400,fx=300,toms=70)
PUMP=(.10,.10); ROOM=(.8,.7); MUSIC=1.4; FX=.85; MOTOR=.28
# ------------------------------------------------------------- the real sounds on top
def log(f): z=np.load(f'{HERE}/data/{f}.npz'); P=z['P']; return P[:,0],P[:,8:12],float(z['tg'])
GO,WI,BO,AI,HI,WY,LP=[BT*q for q in (5,9,13,19,25,32,37)]; HIT=14.0; LEAD=.25
def effects(m):
    H,F,=log('h'),log('f'); GAP=F[2]-H[2]; HF=HIT+4*GAP; ts=np.arange(0,DUR,.01); hov=float(np.median(H[1][H[0]<-.2])); rps=np.full((len(ts),4),hov); g=np.zeros(len(ts)); rate=np.ones(len(ts)); air=np.zeros(len(ts))
    def seg(a,b,L,f,v,r=1.,w=0.):
        """a shot: the log's motors at the film's time, and the air rushing by (w)"""
        q=(ts>=a)&(ts<b); u=ts[q]-a; T=f(u); rps[q]=np.stack([np.interp(T,L[0],L[1][:,i]) for i in range(4)],1); e=np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); g[q]=v*e; rate[q]=r; air[q]=(w(u) if callable(w) else w)*e
    if OPENING=='A': seg(0,GO,F,lambda u:-.05+u*.05,1.,.25,.4)
    if OPENING=='B': seg(0,GO,F,lambda u:np.where(u<1.1,-.46+u*.37,-.053+(u-1.1)*.06),1.,.8,lambda u:np.interp(u,[0,1.1,1.6,2.5],[.2,1.2,.9,.3])); q=ts<GO; g[q]*=np.interp(ts[q],[0,.9,1.2,1.9,2.5],[.35,1.2,1.3,.5,.2])
    seg(GO,WI,H,lambda u:.03+.30*u,.9,.7,lambda u:.4+.3*u); seg(WI,BO,H,lambda u:.55+1.15*u,.0,1.,lambda u:.35+.15*u); seg(AI,HI,F,lambda u:.55+.45*u,.45,.5,lambda u:np.interp(u,[0,.5,3],[.7,1.3,1.5])); seg(HI,HF+.05,H,lambda u:0*u+5.,.0,1.,lambda u:np.interp(u,[0,.5,1.5,1.5+4*GAP],[.5,1.1,.7,.5])); seg(WY,LP,F,lambda u:.75+.03*u,.0,.2,.45)
    # the kit sets its level by the film's middle motor speed, and these are off most of the time: an off motor is turned down, not handed over as 0
    r=rps/hov; g=g*np.clip((r.min(1)-.25)/.15,0,1); rps=np.where(r<.25,hov,rps); m.motors(ts,rps,rate,g); m.wind(ts,air*1.5)
    assert np.abs(m.b['motor']).max()<3,'the motors are far too loud'
    P=lambda n,t,v=.4,p=0.,s=0.,**k: m.play('hits/'+n,t,v,p,s,**k)
    if OPENING=='A': P('metalclick',.05,.8,0,-1); P('metallatch',.10,.5,0,-3); m.whoosh(.5,.5,-9,-.3,.5); m.whoosh(1.7,.4,-10,.3,.6)
    if OPENING=='B': m.whoosh(1.05,.9,-5,-.3,.9); m.whoosh(1.15,.5,0,-.2,.9); P('metalclick',1.35,.6,0,-1)
    if OPENING=='C': P('metallatch',.10,.4,-.3,5); P('metalclick',1.31,.9,.1,-3); P('plank_medium_001',1.33,.5,.1,-2); P('metallatch',1.36,.5,.1,0); m.whoosh(1.8,.4,-6,-.3,.3)
    if OPENING=='D': P('soft_heavy_000',.02,.55,-.2,-4); P('generic_light_001',.35,.3,.2,-2); P('generic_light_002',.8,.25,-.3,1); P('glass_light_001',1.3,.15,.3,3); P('generic_light_001',1.9,.2,.1,4)
    def teach(a,go,slow):
        P('cloth2',a+.2,.25,.1); [P('wood_light_00%d'%i,a+go+1.05*slow+d,.45,p,6) for i,d,p in ((1,0,-.4),(2,.02,0))]; P('wood_medium_001',a+go+1.05*slow+.10,.5,.1,2)
    if OPENING=='E': teach(0,.5,1.); m.whoosh(.95,.3,2,-.3,.2)
    m.whoosh(GO+.05,.5,-3,-.1,.8); P('cloth1',GO+.9,.2,.3); m.whoosh(WI+.08,.45,-8,-.4,.4); m.whoosh(WI+1.2,.35,-5,-.3,.5); teach(BO,.35,1.25); m.whoosh(AI+.1,.55,-4,.6,-.2); m.whoosh(AI+1.1,.45,-3,.7,-.3); m.whoosh(AI+2.1,.45,-2,.7,-.3)
    m.whoosh(HIT-.35,.75,-7,-.5,-.3); m.whoosh(HF-.30,.6,-5,.5,.4)
    for t,p,v in ((HIT,-.4,1.),(HF,.4,.75)):
        m.hit('drone',t,.9*v,p); P('punch_heavy_001',t,.7*v,p,-5); P('soft_heavy_000',t+.005,.8*v,p,-3); P('plate_heavy_001',t+.01,.30*v,p,-2)
        for i,(d,q) in enumerate(((.25,-.2),(.38,.2),(.55,0),(.8,.3),(1.05,-.3))): P(m.pick('generic_light_00?'),t+d,.30*v-.04*i,float(np.clip(p+q,-1,1)),i)
    P('metalclick',WY+.16,.45,-.2,3); P('metalclick',WY+.76,.45,.2,5); P('cloth1',LP+.1,.3); P('metalclick',LP+1.06,.9,.1,-3); P('plank_medium_001',LP+1.08,.5,.1,-2); P('metallatch',LP+1.11,.5,.1,0)
