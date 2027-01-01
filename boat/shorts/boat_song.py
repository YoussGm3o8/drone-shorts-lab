"""The moving boat short. One song for the five versions, 120 bpm, one drop: the drone hitting the sea at 14.0.
FEEL: a party below deck while everything above goes wrong. STYLE: Irish jig.
BAND: fiddle (recorded violin), tin whistle, button accordion on the off beats, bodhran, spoons, strummed guitar, boots on a wooden floor. The whole pub joins on the drop.
9 bars of four beats, three notes to a beat, E minor (Em D C D twice, the drop on Em). My own tune. The end runs into frame 0.
BOAT_V=A python3 kit.py make boat_song.py out video.mp4     the letter picks the opening the real sounds follow, the song stays the same"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','sound'))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); DUR=18.; DROP=14.; BEATS=36; NR=np.random.default_rng(1912); V_=os.environ.get('BOAT_V','A')
_c={}
def memo(f):
    def g(n,d,**k): q=(f.__name__,n,round(d,3),*k.items()); _c[q]=_c[q] if q in _c else f(n,d,**k); return _c[q]
    return g
def loud(x): return x/(np.sqrt((x[:int(.25*SR)]**2).mean())+1e-9)*.12
@memo
def fiddle(n,d):
    """the nearest recorded violin note, cut in quickly like a short bow stroke, with a little bow noise and a played second string underneath"""
    D=orch()['vln']; k=min(D,key=lambda q:abs(q-n)); f=D[k][sorted(D[k])[0]][0]; x=shift(load(f),n-k).mean(1); e=np.abs(x); i=int(np.argmax(e>.35*e.max())); x=x[max(0,i-60):]
    N=int((d+.05)*SR); x=np.pad(x,(0,max(0,N-len(x))))[:N]; t=np.arange(N)/SR; x=loud(x); f0=440*2**((n-69)/12)
    v=f0*(1+.004*np.sin(2*np.pi*5.8*t)*np.clip(t/.18,0,1)); p=np.cumsum(v)/SR; w=2*(p%1)-1; w=filt(w,260,5200); w=loud(w); b=filt(NR.normal(size=N),1800,7000)*np.exp(-t/.022)*.05
    return (x+.42*w+b)*adsr(N,.006,.10,.78,.045,d)*(1+.35*np.exp(-t/.05))
@memo
def whistle(n,d):
    """tin whistle: nearly a pure tone, a breath, and a quick cut of the note above to start it"""
    N=int((d+.05)*SR); t=np.arange(N)/SR; f0=440*2**((n-69)/12); cut=np.where(t<.022,2**(2/12),1.); f=f0*cut*(1-.012*np.exp(-t/.02))*(1+.005*np.sin(2*np.pi*5.2*t)*np.clip((t-.10)/.2,0,1)); p=2*np.pi*np.cumsum(f)/SR
    x=np.sin(p)+.20*np.sin(2*p)+.07*np.sin(3*p)+.05*filt(NR.normal(size=N),f0*.9,f0*2.4)*(1+3*np.exp(-t/.015)); return x*adsr(N,.007,.08,.85,.035,d)*.2
@memo
def box(n,d):
    """button accordion: three reeds a hair apart, bright, quick to speak"""
    N=int((d+.04)*SR); t=np.arange(N)/SR; f=440*2**((n-69)/12); x=0
    for k,(q,a) in enumerate(((1.,1.),(1.0075,.8),(.9935,.7),(2.001,.35))): p=(f*q*t+k*.31)%1; x=x+a*((p<.32).astype(float)-.32)
    x=filt(x,180,4600)+.4*filt(x,900,2200); return x*adsr(N,.010,.12,.8,.03,d)*.2
@memo
def string(n,d,br=.5):
    """one plucked steel string"""
    f=440*2**((n-69)/12); P=SR/f; L=int(P); fr=P-L-.5; fr=fr%1; N=int(min(d+.12,.9)*SR); e=NR.uniform(-1,1,L); e=lfilter([br,1-br],[1],e); x=np.zeros(N); x[:L]=e; g=.996*(.5**(1/(f*.55)))
    a=np.zeros(L+3); a[0]=1; a[L]=-g*.5*(1-fr); a[L+1]=-g*.5; a[L+2]=-g*.5*fr; y=lfilter([1.],a,x); return filt(y,70,7000)*adsr(N,.0006,1.2,.5,.10,d)*.5
def strum(ch,d,up=False):
    n=[string(q,d) for q in (ch[::-1] if up else ch)]; st=int(.007*SR); N=max(map(len,n))+st*len(n); o=np.zeros(N)
    for i,x in enumerate(n): o[i*st:i*st+len(x)]+=x*(.9 if up else 1.)
    return o*.4
def bodhran(kind):
    """the round drum on the knee: low stroke, high stroke, a scrape"""
    n=int(.42*SR); t=np.arange(n)/SR; f={'l':78,'h':132,'g':118}[kind]; f=f*(1+.42*np.exp(-t/.030)); p=2*np.pi*np.cumsum(f)/SR; dec={'l':.13,'h':.065,'g':.03}[kind]
    x=np.sin(p)*np.exp(-t/dec)+.35*np.sin(1.59*p)*np.exp(-t/(dec*.6))+.16*np.sin(2.14*p)*np.exp(-t/(dec*.4))+.45*filt(NR.normal(size=n),700,4200)*np.exp(-t/.005); return np.tanh(1.4*x)*env(n,.0006,.05)[:,0]
def spoons():
    n=int(.08*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*2350*t)*np.exp(-t/.010)+.7*np.sin(2*np.pi*3920*t)*np.exp(-t/.007)+.5*filt(NR.normal(size=n),2500,9000)*np.exp(-t/.004))*env(n,.0003,.02)[:,0]
def boots():
    """a room of people stamping on planks: several heels a few milliseconds apart"""
    n=int(.40*SR); t=np.arange(n)/SR; o=np.zeros(n)
    for k in range(6):
        a=NR.uniform(0,.016); q=np.maximum(0,t-a); on=t>=a; o+=on*(np.sin(2*np.pi*(62+NR.uniform(-6,6))*q*(1+.5*np.exp(-q/.02)))*np.exp(-q/.10)+.35*np.sin(2*np.pi*NR.uniform(180,260)*q)*np.exp(-q/.035)+.4*filt(NR.normal(size=n),250,2600)*np.exp(-q/.012))
    return np.tanh(.5*o)*env(n,.0006,.05)[:,0]
E3=(0,.36,.68)                                                             # the lilt: the first of three notes is held a little longer
def at3(k): return k//3+E3[k%3]
def tri(s,name,snd,pat,b0,b1,g=1.,p=0.,duck=False):
    """a pattern of three steps a beat. X x o as in the kit"""
    lv={'X':1.05,'x':.85,'-':.6,'o':.36}; k=0
    while b0+k//3<b1:
        c=pat[k%len(pat)]
        if c in lv:
            b=b0+at3(k); s.add(name,snd() if callable(snd) else snd,b,g*lv[c]*(1+s.r.uniform(-.09,.09)),p); s.log.append((name,b))
            if duck: s.kicks.append((s.T(b),lv[c]))
        k+=1
# the tune keeps this rhythm in every bar: (step of twelve, steps long)
RT=[(0,2),(2,1),(3,1),(4,1),(5,1),(6,1),(7,1),(8,1),(9,2),(11,1)]
TUNE=dict(Em=(76,71,74,76,79,78,76,74,76,71),D=(74,69,74,76,78,76,74,71,69,71),C=(72,67,72,74,76,79,78,76,74,72),D2=(74,78,81,78,74,76,78,74,71,74))
CHD=dict(Em=(40,(52,59,64,67,71)),D=(38,(50,57,62,66,69)),C=(36,(48,55,60,64,67)),D2=(38,(50,57,62,66,69))); CH=['Em','D','C','D2','Em','D','C','Em','D2']
def third(n):
    """two steps down in the scale of the tune"""
    q=[k for k in range(n-1,n-6,-1) if k%12 in(4,6,7,9,11,0,2)]; return q[1]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(28,0)
    CHS=['Em','D','C','D2','Em','C','D2','Em','D2']; lo,hi,gh=bodhran('l'),bodhran('h'),bodhran('g'); SP=spoons()
    tri(s,'drum',lo,'x.....x.....',0,Z,1.,duck=True); tri(s,'drumh',hi,'...x..'+'...x.x',0,Z,.8,.1); tri(s,'drumg',gh,'.oo.oo.oo.o.',0,Z,.8,-.1)
    tri(s,'spoons',SP,'..o..o..o..o',0,8,.7,.35); tri(s,'spoons',SP,'x.ox.ox.oxoo',8,Z,.8,.35)
    tri(s,'boots',boots,'x..x..x..x..',D,Z,1.); tri(s,'boots',boots,'x.....x.....',16,D,.55); C=clap(); tri(s,'claps',C,'...x.....x..',D,Z,1.,-.15)
    for i,c in enumerate(CHS):
        b=4*i; up=b>=D; r,ch=CHD[c]; T=TUNE[c]; L=[(at3(k),(at3(k+l) if k+l<12 else 4)-at3(k)-.03,n,1.08 if k%3==0 else .84) for (k,l),n in zip(RT,T)]
        s.notes('fiddle',fiddle,L,b,1.,-.12)
        if i>=2: s.notes('whistle',whistle,[(t,d,n+12,v) for t,d,n,v in L],b,.55 if i<4 else (.8 if not up else 1.1),.25)      # the whistle joins as the boat leaves
        if up: s.notes('fiddle2',fiddle,[(t,d,third(n),v) for t,d,n,v in L if t%1<.01],b,.8,.3)
        for q in range(4):                                                  # off beats of the accordion, bass and strum of the guitar
            g=.8 if i<4 else 1.; s.notes('box',box,[(q+E3[1],.20,list(ch[2:]),.7*g),(q+E3[2],.24,list(ch[2:]),1.*g)],b,1.,.2)
            s.add('guitar',strum(ch,.42),b+q,1. if q%2==0 else .8,-.3); s.add('guitar',strum(ch[2:],.2,True),b+q+E3[2],.6,-.3)
            n=r+(12 if r<40 else 0) if q%2==0 else r+7+(12 if r+7<40 else 0); s.notes('bass',string,[(q,.55,n,1.)],b,1.)
            if up: s.notes('sub',lambda n,d:sub808(n,d,1.3,.4,.6),[(q,.5,n-12 if n-12>=33 else n,1.)],b,1.)
    # one build, one drop, the beat stays under it
    s.add('fx',riser(4*s.b,300,5200),D-4,.5); tri(s,'roll',hi,'ooo---xxxXXX',D-4,D,.7); s.add('fx',crash(1.1),D,.6); s.add('fx',crash(.6),0,.16)
    s.notes('drone',box,[(0,3.95,[52,59],.6)],D-4); s.notes('drone',box,[(0,7.95,[40+12,59,64],.9)],D)
    return s
LEVEL=dict(drum=-18,drumh=-24,drumg=-30,spoons=-31,boots=-18.5,claps=-25,fiddle=-15.5,fiddle2=-24,whistle=-22,box=-23,guitar=-22,bass=-20,sub=-20,fx=-29,roll=-27,drone=-27)
SPACE=dict(fiddle=(.20,.03),fiddle2=(.25,0),whistle=(.26,.05),box=(.16,0),guitar=(.10,0),claps=(.22,0),spoons=(.15,0),boots=(.14,0),fx=(.2,0),drone=(.2,0)); LOW=dict(fiddle=190,fiddle2=190,whistle=500,box=230,guitar=130,claps=350,spoons=1500,fx=300,boots=38,drum=45,drone=140)
PUMP=(.16,.12); ROOM=(.9,.7); MUSIC=1.4; FX=.85; MOTOR=.34
# ------------------------------------------------------------- the real sounds on top, out of the flight log
OPEN=dict(A='oa',B='ob',C='oc',D='od',E='oe')
SHOT=dict(oa=(3.,230.75,.95),ob=(3.,119.,1.),oc=(3.,228.3,1.),od=(3.,157.5,1.05),oe=(3.,97.8,.92),lift=(2.,98.9,1.05),leave=(2.5,121.,1.),low=(1.5,163.9,1.35),away=(2.,166.6,1.),empty=(1.5,197.3,1.3),down=(1.5,232.55,1.),splash=(1.5,234.10,.8),sink=(2.5,236.15,1.15))
BODY=['lift','leave','low','away','empty','down','splash','sink']; WET=234.13
NEAR=dict(oa=.55,ob=.12,oc=.8,od=.3,oe=1.,lift=1.,leave=.75,low=1.,away=.6,empty=.45,down=.9,splash=.9,sink=0.)
BOATN=dict(oa=0,ob=1.,oc=0,od=.6,oe=.35,lift=.4,leave=.9,low=0,away=.22,empty=0,down=0,splash=0,sink=0); SEA=dict(oa=.35,ob=1.,oc=.2,od=.8,oe=.4,lift=.5,leave=.8,low=.35,away=.35,empty=.6,down=.9,splash=1.,sink=0.)
def flat(names):
    o=[]; t=0
    for n in names: o.append((n,t,*SHOT[n])); t+=SHOT[n][0]
    assert abs(t-DUR)<1e-6; return o
def effects(m):
    a=np.load(os.path.join(os.environ.get('BOAT_DATA','data'),'stock.npz'))['a']; lt,rp=a[:,0],a[:,8:12]; r=np.random.default_rng(5); ts=np.arange(0,DUR,.01); C=flat([OPEN[V_]]+BODY); N=int(DUR*SR); T=np.arange(N)/SR
    rps=np.full((len(ts),4),80.); g=np.zeros(len(ts)); rate=np.ones(len(ts)); bg=np.zeros(len(ts)); sg=np.zeros(len(ts))
    for n,a0,d,T0,sp in C:
        q=(ts>=a0-1e-6)&(ts<a0+d); u=ts[q]-a0; L=T0+sp*u; R=np.stack([np.interp(L,lt,rp[:,k]) for k in range(4)],1); rps[q]=np.maximum(R,1.); f=np.clip(u/.05+(a0==0),0,1)*np.clip((d-u)/.05,0,1)
        g[q]=NEAR[n]*f*np.clip(R.mean(1)/60,0,1); rate[q]=sp; bg[q]=BOATN[n]; sg[q]=SEA[n]
    m.motors(ts,rps,rate,g)
    sm=lambda y,w=9: np.interp(T,ts,np.convolve(np.pad(y,w//2,'edge'),np.ones(w)/w,'valid')[:len(ts)])
    # the sea: noise that swells, the boat: a slow one-lung diesel far under the music, underwater: a dull hum
    nz=np.stack([filt(NR.normal(size=N),260,3800) for _ in (0,1)],1); sw=.55+.45*np.sin(2*np.pi*.42*T)*np.sin(2*np.pi*.17*T+1); m.add(nz/nz.std()*(.050*sm(sg)*sw)[:,None],0,1.,0.,'amb',.1)
    f=9.*(1+.02*np.sin(2*np.pi*.7*T)); ph=np.cumsum(f)/SR; k=np.exp(-(ph%1)/.16); e=k*(np.sin(2*np.pi*58*T)+.6*np.sin(2*np.pi*97*T)+.5*filt(NR.normal(size=N),120,700)); m.add(e*sm(bg)*.10,0,1.,-.1,'amb',.1)
    st={n:a0 for n,a0,*_ in C}
    if V_=='E' or 'lift' in st: m.whoosh(st['lift']+.25,.40,-3)
    m.whoosh(st['leave']-.02,.45,-7,-.5,.5); m.whoosh(st['low'],.35,-1,.5,-.4); m.whoosh(st['away']+.02,.45,-4,.4,-.5); m.whoosh(st['empty'],.4,-6,-.3,.4)
    # two short beeps of a low battery, as an alarm on the drone would give
    for k in range(4): n=int(.07*SR); t=np.arange(n)/SR; m.add(np.sign(np.sin(2*np.pi*2730*t))*.5*env(n,.002,.01)[:,0],st['low']+.10+.15*k,.16,.15,'fx',.12)
    # the splash
    def splash(at,v,st_=0.,p=0.):
        n=int(1.5*SR); t=np.arange(n)/SR; x=np.stack([filt(NR.normal(size=n),300,7500) for _ in (0,1)],1); x/=x.std(); y=x*(np.exp(-t/.05)*.5+np.clip(t/.06,0,1)*np.exp(-t/.26)*.55)[:,None]; lo=np.sin(2*np.pi*np.cumsum(150*np.exp(-t/.06)+48)/SR)*np.exp(-t/.12)
        m.add(y*.33+lo[:,None]*.8,at,v,p,'fx',.25)
        for _ in range(26): a=at+.12+abs(NR.normal(0,.40)); f=NR.uniform(700,2300); q=int(.05*SR); u=np.arange(q)/SR; m.add(np.sin(2*np.pi*f*(1+2.5*u)*u*1.)*np.exp(-u/.012),a,v*NR.uniform(.05,.14),NR.uniform(-.7,.7),'fx',.2)
    hit=st['splash']+(WET-234.10)/.8; splash(hit,1.); m.hit('drone',hit,.55,0,-4,.2)
    # under water: low rumble, bubbles that climb
    a=st['sink']; d=SHOT['sink'][0]; n=int(d*SR); t=np.arange(n)/SR; w=np.stack([filt(NR.normal(size=n),40,240) for _ in (0,1)],1); m.add(w/w.std()*.10*(np.clip(t/.04,0,1)*np.clip((d-t)/.10,0,1))[:,None],a,1.,0,'amb',.1); m.whoosh(a-.05,.6,-12)
    for k in range(46):
        at=a+.05+(d-.35)*NR.beta(1.,1.6); f=NR.uniform(260,900); q=int(NR.uniform(.05,.12)*SR); u=np.arange(q)/SR; m.add(np.sin(2*np.pi*f*(u+3.2*u*u))*np.exp(-u/.035)*np.minimum(1,u/.004),at,NR.uniform(.10,.30),NR.uniform(-.6,.6),'fx',.25)
    if V_=='B': splash(1.25,.22,p=.4); splash(2.35,.25,p=.4)                    # the bow into a wave
    if V_=='A': m.whoosh(.05,.35,-5)
    if V_=='C': m.whoosh(1.55,.35,-2,.4,-.4)
    if V_=='D': m.whoosh(.1,.35,-3,-.2,.6)
    if V_=='E': m.play('hits/wood_light_002',.55,.35,0,-3,send=.2)
    m.whoosh(DUR-.12,.25,1)
