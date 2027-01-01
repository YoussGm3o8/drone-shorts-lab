"""Same drone, same brick, four spots. One song, one tempo (180), one drop: the brick on the arm goes down at 17.33 s. The same song under all five openings.
FEEL: a cheeky TV game show, everybody leaning in. STYLE: big band mambo in D minor.
BAND: congas, timbales with their bell, clave, upright bass playing tumbao, piano montuno, recorded trombones, saxes and trumpets.
17 bars. Bar 0 holds, then three rounds of Dm Gm A7 A7, the fourth round is the drop. The trombone riff keeps its rhythm all the way.
python3 kit.py make fb_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os,math; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=1/3; DUR=68*BT; DROP=52*BT; BEATS=68; NR=np.random.default_rng(31); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12)
_c={}
def memo(f):
    def g(*a): k=(f.__name__,)+tuple(round(x,3) if isinstance(x,float) else x for x in a); _c[k]=_c[k] if k in _c else f(*a); return _c[k]
    return g
# ------------------------------------------------------------- the band
@memo
def piano(n,d):
    """bright upright: stiff strings, three a note, the hammer, louder partials die first"""
    m=int((d+.30)*SR); t=np.arange(m)/SR; f=hz_(n); o=np.zeros((m,2)); B=.0004*(f/260)
    for k in range(1,15):
        q=f*k*math.sqrt(1+B*k*k)
        if q>11000: break
        a=k**-1.05*(1 if k%7 else .25)*math.exp(-k*.035); dec=(1.5*(260/f)**.5)/(1+.35*k)
        for j,c in enumerate((-.9,.1,1.)): s=np.sin(2*np.pi*q*2**(c/1200)*t+NR.uniform(0,6.28))*a*np.exp(-t/dec); o[:,0]+=s*(1.1-.1*j); o[:,1]+=s*(.9+.1*j)
    h=filt(NR.normal(size=m),700,5000)*np.exp(-t/.006); o+=.35*(h/np.abs(h).max())[:,None]*np.abs(o).max()*.5; return norm(np.tanh(1.4*norm(o)))*env(m,.001,.02)*np.where(t>d,np.exp(-(t-d)/.05),1)[:,None]
@memo
def bass(n,d):
    """plucked upright"""
    m=int((d+.10)*SR); t=np.arange(m)/SR; f=hz_(n)*(1+.012*np.exp(-t/.03)); p=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(k*p+k)*k**-1.1*np.exp(-t*(1.6+1.9*k)) for k in range(1,11)); c=filt(NR.normal(size=m),250,1800)*np.exp(-t/.012); x=norm(x)+.22*norm(c); return norm(filt(np.tanh(1.8*x),34,2600))*env(m,.003,.05)[:,0]
@memo
def drumhead(f,dec,ring,slap,drop):
    m=int(.38*SR); t=np.arange(m)/SR; p=2*np.pi*np.cumsum(f*(1+drop*np.exp(-t/.012)))/SR; x=np.sin(p)*np.exp(-t/dec)+ring*np.sin(1.593*p+1)*np.exp(-t/(dec*.55))+ring*.6*np.sin(2.136*p+2)*np.exp(-t/(dec*.4))+ring*.35*np.sin(2.653*p)*np.exp(-t/(dec*.3)); h=filt(NR.normal(size=m),900,7000); x=norm(x)+slap*norm(h)*np.exp(-t/.007); return norm(x)*env(m,.0006,.03)[:,0]
CO=lambda:drumhead(220,.13,.35,.25,.18); CL=lambda:drumhead(146.8,.15,.35,.20,.18); CS=lambda:drumhead(330,.035,.8,1.3,.10); CT=lambda:drumhead(190,.030,.3,.35,.05)     # open high, open low, slap, touch
TH=lambda:drumhead(440,.16,.9,.5,.06); TLO=lambda:drumhead(293.7,.20,.9,.5,.06)
@memo
def tbell(f=560.):
    m=int(.30*SR); t=np.arange(m)/SR; x=sum(a*np.sin(2*np.pi*f*r*t+r) for r,a in ((1,1),(1.51,.8),(2.42,.5),(3.37,.4),(4.9,.25)))*np.exp(-t/.055); return norm(np.tanh(1.8*norm(x)))*env(m,.0006,.05)[:,0]
@memo
def wood(f): m=int(.09*SR); t=np.arange(m)/SR; return norm(np.sin(2*np.pi*f*t)*np.exp(-t/.013)+.3*np.sin(2*np.pi*f*2.6*t)*np.exp(-t/.005))*env(m,.0005,.02)[:,0]
@memo
def casc(): m=int(.06*SR); t=np.arange(m)/SR; return norm(filt(NR.normal(size=m),2600,9000)*np.exp(-t/.010)+.25*np.sin(2*np.pi*1900*t)*np.exp(-t/.014))*env(m,.0005,.02)[:,0]
@memo
def reed(n,d,bright):
    """two saxes: saw and square through a nose, a fall in pitch at the start"""
    m=int((d+.08)*SR); t=np.arange(m)/SR; o=np.zeros((m,2))
    for j,c in enumerate((-.06,.07)):
        f=hz_(n+c)*2**((-.35*np.exp(-t/.018)+.10*np.sin(2*np.pi*5.5*t+j)*np.clip((t-.15)/.2,0,1))/12); x=saw(f,.3*j)+.45*np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)); x=filt(x,90,1900+2200*bright)+.7*filt(x,500,1000)+.45*filt(x,1300,2100); x=np.tanh(1.6*norm(x)+.12*filt(NR.normal(size=m),1500,6000)); o+=pan2(x,(-.3,.3)[j])
    return norm(o)*adsr(m,.014,.25,.72,.035,d)[:,None]
@memo
def trumpet(ch,d,fall):
    """a section of them, the tone opens with the blow. fall: how far the last bit slides down"""
    m=int((d+.10)*SR); t=np.arange(m)/SR; o=np.zeros((m,2))
    for i,n in enumerate(ch):
        for j in range(2):
            b=NR.uniform(-.05,.05)-.5*np.exp(-t/.016)+.12*np.sin(2*np.pi*(5.6+.3*j)*t+i)*np.clip((t-.12)/.2,0,1)-fall*np.clip((t-d*.55)/(d*.55),0,1)**1.6; x=saw(hz_(n+b),NR.uniform()); k=np.clip(t/.030,0,1)*np.exp(-t/1.2); y=filt(x,250,1500)*.9+filt(x,1200,3400)*.9*k+filt(x,3000,8500)*.55*k**2; o+=pan2(y,(i-(len(ch)-1)/2)*.35+(j-.5)*.2)
    return norm(np.tanh(1.5*norm(o)))*adsr(m,.008,.20,.70,.045,d)[:,None]
_D=orch()
@memo
def tbn(n,d,loud):
    k=min(_D['tbn'],key=lambda q:abs(q-n)); v=sorted(_D['tbn'][k]); x=shift(load(_D['tbn'][k][v[-1 if loud else 0]][0]),n-k); x=x[int(.035*SR):]; m=min(len(x),int((d+.07)*SR)); return x[:m]*env(m,.004,.07)
# ------------------------------------------------------------- the chart. Each round: Dm, Gm, A7, A7
Dm,Gm,A7=0,1,2; SEQ=[Dm]+[Dm,Gm,A7,A7]*4; CHD={Dm:(62,65,69),Gm:(62,67,70),A7:(61,64,67)}; ROOT={Dm:(38,33),Gm:(31,38),A7:(33,40)}
MA=[0,1,1.5,2.5,3.5]; MB=[.5,1.5,2.5,3.5]                                    # montuno, two bars long
TA=[(0,.30),(1.,.20),(1.5,.45),(3.,.20),(3.5,.35)]                           # the trombone riff's rhythm, every bar
TN={Dm:(50,53,57,56,57),Gm:(50,55,58,57,55),A7:(49,52,55,57,58)}; HI={Dm:(74,77,81),Gm:(74,79,82),A7:(73,76,81)}; TN2=(49,52,55,52,49)
UP={Dm:{50:53,53:57,57:62,56:61},Gm:{50:55,55:58,58:62,57:60},A7:{49:52,52:55,55:61,57:61,58:64}}        # the second trombone, the next note of the chord above
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,68; assert (D,s.first)==(52,0),(D,s.first)
    K=norm(load('drums/drum_bass_soft').mean(1))[:int(.3*SR)]*env(int(.3*SR),.001,.1)[:,0]; RI=load('drums/drum_cymbal_closed').mean(1); SN=norm(load('drums/drum_snare_soft').mean(1))[:int(.14*SR)]*env(int(.14*SR),.001,.06)[:,0]; SP=load('drums/drum_splash_hard')
    sw=dict(div=2)
    # the engine, from frame 0 to the last
    s.seq('kick',K,'x..xx...',0,Z,1.,duck=True,**sw); s.seq('conga',CT,'o.o.oo..',0,Z,.55,-.25,**sw); s.seq('conga',CS,'..X.....',0,Z,.85,-.25,**sw); s.seq('conga',CO,'......xx',0,Z,1.,-.25,**sw); s.seq('conga',CL,'...........x....',4,Z,.9,-.35,**sw)
    s.seq('clave',lambda:wood(2480.),'..x.x...x..x..x.',4,Z,1.,.35,**sw); s.seq('clave',lambda:wood(2480.),'x..x..x.',0,4,1.,.35,**sw)
    s.seq('casc',casc,'x.x.xx.xx.xx.x.x',4,Z,.9,.3,**sw); s.seq('casc',casc,'x.xx.x.x',0,4,.9,.3,**sw)
    for a,b in ((0,8),(16,24),(32,Z)): s.seq('bell',lambda:tbell(),'x.x.x.x.',a,b,.9,.2,**sw); s.seq('bell',lambda:tbell(840.),'...o..oo',a,b,.8,.25,**sw)
    s.seq('hat',lambda:RI,'..x...x.',0,Z,1.,-.1,**sw); s.seq('snare',SN,'..x...x.',D,Z,1.,0,**sw)
    for i,c in enumerate(SEQ):
        b=4*i; nx=SEQ[(i+1)%17]; r,f=ROOT[c]; up=b>=D; light=b in(24,28)
        # tumbao: the last note already belongs to the next bar
        if i==0: s.add('bass',bass(r,1.2*BT),0,1.)
        s.add('bass',bass(f,1.3*BT),b+1.5,.95); s.add('bass',bass(ROOT[nx][0],1.9*BT if i<16 else .95*BT),b+3,1.)
        if up: s.add('bass',bass(r,.8*BT),b,.9)
        A,B_,C=CHD[c]
        for k,q in enumerate(MA if i%2 else MB):
            lo,hi=((A,C),(B_,A+12),(C,B_+12),(B_,A+12),(C,B_+12))[(k+(0 if i%2 else 1))%5]; d=(.55 if q%1 else .45)*BT; v=1. if q%1 else .85
            for n in (lo,lo+12) if k%2 else (A,B_,C): s.add('piano',piano(n+(12 if k%2 else 0),d),b+q,v*(.9 if k%2 else .62),.12)
        # trombones
        N=TN[c] if not(c==A7 and i%4==0) else TN2
        for (t,d),n in zip(TA,N):
            if light and t>=3: continue
            s.add('tbn',tbn(n,d*1.5*BT,b>=8),b+t,(.62 if light else .8 if b<8 else .9 if not up else 1.),-.18)
            if b>=32 and not light: s.add('tbn2',tbn(UP[c][n],d*1.5*BT,True),b+t,.8,.22)
            if 16<=b<24 or b>=32: s.add('sax',reed(n+12,d*1.35*BT,.3 if not up else .8),b+t,.9 if not up else 1.)
        # trumpets answer in the gaps, then take over at the drop
        T=tuple(n+12 for n in (A,B_,C)); T2,T3=(HI[c],HI[nx])
        if i in(1,3): s.add('tpt',trumpet(T,.30*BT,0.),b+2.5,.75)
        if b in(8,16): s.add('tpt',trumpet(T,.35*BT,0.),b+2.,.7); s.add('tpt',trumpet(T,.9*BT,1.5),b+2.5,.75)
        if 32<=b<44 and i%2==0: s.add('tpt',trumpet(T,.30*BT,0.),b+2.,.8); s.add('tpt',trumpet(T,.30*BT,0.),b+2.5,.8)
        if up:
            for t,d,f_ in ((0,.45,0.),(1.5,.35,0.),(2.,.35,0.),(3.5,.45 if i<16 else .42,0.)): s.add('tpt',trumpet(T3 if t==3.5 else T2,d*BT,f_),b+t,1.)
            if i==14: s.add('tpt',trumpet((79,86),.8*BT,4.),b+2.6,.55)
    s.add('tpt',trumpet((74,77,81),.45*BT,0.),0,.9); s.add('tpt',trumpet((74,77,81),.35*BT,0.),1.5,.8)
    # one build, two bars: saxes and trumpets climb, timbales roll in
    for j,(n,ch) in enumerate(((57,(69,73,76)),(61,(73,76,79)))):
        m=int((3.9*BT+.10)*SR); s.add('swell',trumpet(ch,3.9*BT,0.)[:m]*np.linspace(.22+.33*j,.55+.45*j,m)[:,None],D-8+4*j,1.); m=int((3.9*BT+.08)*SR); s.add('swell',reed(n,3.9*BT,.5)[:m]*np.linspace(.2+.3*j,.5+.5*j,m)[:,None],D-8+4*j,.7)
    s.seq('timb',TH,'x...x...x.x.x.xx',D-8,D-4,.55,.3); s.seq('timb',TH,'xxxx..xxxx',D-4,D-1.5,.85,.3); s.seq('timb',TLO,'....xx',D-4,D-2.5,.85,.1); s.seq('timb',TLO,'X.XXXX',D-1.5,D,1.,.1)
    s.seq('timb',TH,'X.xx',23,24,.8,.3); s.seq('timb',TLO,'xxX.',31,32,.8,.1); s.seq('timb',TH,'xxX.',Z-1,Z,.7,.3); s.seq('timb',TLO,'X.x.',7,8,.7,.1)
    s.add('fx',SP,D,.9); s.add('fx',crash(1.1),D,.5); s.add('fx',SP,0,.5); s.add('fx',SP,32,.4)
    # the drop is the biggest part: everything before it sits a little lower, moved on bar lines only
    c=s.curve([(0,.92),(7.8,.92),(8,.82),(31.8,.82),(32,.88),(44,.86),(51.7,.90),(52,1.16),(66,1.16),(67.8,1.02),(68,.92),(80,.92)])[:,None]
    for k in ('tbn','tbn2','sax','tpt','piano','bass','kick','conga','bell'): s.bus[k]*=c**(1. if k in('tbn','tbn2','sax','tpt') else .6)
    return s
LEVEL=dict(kick=-18,conga=-18.5,clave=-29,casc=-30,bell=-27.5,hat=-31,snare=-25,bass=-16,piano=-20,tbn=-18.5,tbn2=-22,sax=-22.5,tpt=-19.5,swell=-26,timb=-22,fx=-28)
SPACE=dict(conga=(.12,0),clave=(.25,0),casc=(.12,0),bell=(.12,0),piano=(.14,0),tbn=(.20,0),tbn2=(.22,0),sax=(.16,0),tpt=(.24,0),swell=(.28,0),timb=(.18,0),snare=(.15,0),fx=(.15,0)); LOW=dict(conga=90,clave=800,casc=1500,bell=350,piano=170,tbn=75,tbn2=110,sax=170,tpt=280,swell=180,timb=180,hat=3000,snare=200,fx=300)
PUMP=(.14,.09); ROOM=(.6,.6); MUSIC=1.4; FX=.9; MOTOR=.24
# ------------------------------------------------------------- the real sounds on top
def _log(f): P=np.load(f'{HERE}/data/{f}.npz')['P']; return P[:,0],P[:,14:18]
LG={k:_log(f) for k,f in dict(under='under0',top='top0',rope='rope0',arm='arm2').items()}
def dropT(t): return 45.98+.55*t if t<1.3 else 46.695+(t-1.3)*.80
def effects(m):
    ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),60.); g=np.zeros(len(ts)); rate=np.ones(len(ts))
    def seg(a,b,w,f,r,v):
        q=(ts>=a)&(ts<b); u=ts[q]-a; T=np.array([f(x) for x in u]); L=LG[w]; rps[q]=np.stack([np.interp(T,L[0],L[1][:,i]) for i in range(4)],1); g[q]=(v(u) if callable(v) else v)*np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04,0,1); rate[q]=r
    near=lambda c,w=.45,lo=.35:(lambda u:lo+(1-lo)*np.exp(-((u-c)/w)**2)*1.1)            # louder as it comes at the camera
    O=2.667
    if OPENING=='D': seg(0,O,'arm',lambda u:46.18+.06*u,.3,.8)
    if OPENING=='E': seg(0,O,'rope',lambda u:59.35+.8*u,.8,near(1.6,.9,.4))
    seg(O,O+1,'under',lambda u:46.35+u,1,.8); seg(O+1,O+2.667,'under',lambda u:59.75+u,1,near(1.15)); seg(O+2.667,O+3.667,'top',lambda u:46.42+u,1,.8); seg(O+3.667,O+5.333,'top',lambda u:59.8+u,1,near(1.15))
    seg(10.667,12.,'rope',lambda u:46.05+u,1,.8); seg(12.,14.667,'rope',lambda u:59.2+.92*u,.92,near(1.7,.8)); seg(14.667,15.667,'arm',lambda u:45.02+.58*u,.58,.7); seg(15.667,17.333,'arm',lambda u:45.6+.24*u,.4,1.); seg(17.333,21.,'arm',dropT,.7,lambda u:1.1*np.clip((2.5-u)/.5,0,1)); m.motors(ts,rps,rate,g)
    H=m.play
    if OPENING=='A': m.whoosh(.02,.25,2,-.5,.5); ding(m,.05)
    if OPENING=='B': m.whoosh(.05,.5,-3,0,.1); H('hits/plank_medium_002',.333,1.,.1,-5); H('hits/mining_001',.335,.9,.1,-2); H('hits/plank_medium_001',.57,.35,.1,-3)
    if OPENING=='C': m.whoosh(.05,.45,1,-.3,.1); H('hits/cloth2',.10,.4); ding(m,.25)
    if OPENING=='D': m.whoosh(.05,.35,-5,.4,-.4); buzz(m,.9)
    if OPENING=='E': m.whoosh(1.0,.5,-7,-.3,.3); H('hits/creak1',1.35,.35,0,2); m.whoosh(1.9,.5,-7,.3,-.3)
    for a in (O+1,O+3.667): m.whoosh(a+.55,.55,-3,-.2,.2); m.whoosh(a+.95,.35,-7,.2,-.1); ding(m,a+2.5*BT)
    H('hits/cloth3',8.1,.35,0); m.whoosh(8.05,.25,4,.3,-.2); H('hits/cloth2',9.33,.35,.2,1)
    H('hits/creak2',11.25,.35,-.1,3); H('hits/plank_medium_003',11.55,.25,0,-1); m.whoosh(13.0,.55,-4,-.3,.3); m.whoosh(13.6,.6,-8,.3,-.3); H('hits/creak1',13.75,.45,0,1); ding(m,12+4.5*BT)
    X=17.333; m.whoosh(X+.15,.5,-4,-.1,.2); H('hits/mining_002',X+.28,.7,-.05,-3); H('hits/metal_light_001',X+.29,.4,-.05,-3); m.whoosh(X+.85,.5,-5,.1,-.2)
    for q,v in ((1.43,1.),(2.15,.8)): H('hits/mining_001',X+q,v,-.1,-5); H('hits/plate_heavy_002',X+q,.5*v,-.1,-4); H('hits/perc_snap',X+q+.005,.8*v,-.2,2); H('hits/plank_medium_004',X+q+.02,.7*v,0,-4); H('hits/plate_light_001',X+q+.28,.3*v,.3,4); H('hits/plate_light_003',X+q+.41,.22*v,-.4,6)
    buzz(m,X+1.50); H('hits/cloth4',X+.5,.3,.4); m.whoosh(21.02,.3,2,-.5,.3)
def ding(m,t):
    """right answer: two small bells"""
    for k,st in ((0,2),(.09,7)): H=m.play; H('hits/glass_light_001',t+k,.20,.1,st); m.add(bell(86+st,.2,3.5,1.2,.22)[:int(.8*SR)]*.16,t+k,1.,.1,'fx',.25)
def buzz(m,t):
    """wrong answer"""
    n=int(.50*SR); u=np.arange(n)/SR; x=np.sign(np.sin(2*np.pi*116*u))+np.sign(np.sin(2*np.pi*155*u)); m.add(filt(np.tanh(x),90,2600)*env(n,.004,.05)[:,0]*.16,t,1.,0.,'fx',.1)
