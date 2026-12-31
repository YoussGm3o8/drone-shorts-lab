"""The light show short. One song for the five versions, 112.5 bpm, one drop: the chain reaction at 12.8.
FEEL: a warm evening out watching the lights, then your stomach drops. STYLE: amapiano.
BAND: log drum bass, shakers, claps and a rimshot, soft electric piano, a small marimba riff, a pad after the drop.
9 bars, F minor (Fm Db Ab Eb, Fm Db, drop Fm Db Eb). The end runs into frame 0.
LS_V=A python3 kit.py make lightshow_song.py out     the letter picks the opening the real sounds follow, the song stays the same"""
import sys,os; sys.path.insert(0,os.environ['SOUND_KIT']); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dronesound import *; from synth import *; from kit import track
DUR=19.2; DROP=12.8; BEATS=36; NR=np.random.default_rng(47); V_=os.environ.get('LS_V','A')
_c={}
def memo(f):
    def g(n,d): k=(f.__name__,n,round(d,3)); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
@memo
def logd(n,d):
    """the log drum: a round woody thump that bends down into its note and growls a little"""
    f0=440*2**((n-69)/12); N=int((min(d,.55)+.12)*SR); t=np.arange(N)/SR; f=f0*(1+1.1*np.exp(-t/.012)+.10*np.exp(-t/.07)); p=2*np.pi*np.cumsum(f)/SR; m=1.5*np.exp(-t/.09)
    x=np.sin(p+m*np.sin(2*p))+.35*np.sin(2*p)*np.exp(-t/.12)+.22*np.sin(3.01*p)*np.exp(-t/.05); x=np.tanh(1.9*x*np.exp(-t/.30))+.25*filt(NR.normal(size=N),500,2600)*np.exp(-t/.004); return x*adsr(N,.0008,.5,.7,.05,min(d,.55))*.7
@memo
def epiano(n,d):
    f=440*2**((n-69)/12); N=int((d+.5)*SR); t=np.arange(N)/SR; v=1+.10*np.sin(2*np.pi*4.6*t); x=np.sin(2*np.pi*f*t+1.1*np.exp(-t/.35)*np.sin(2*np.pi*f*t))+.22*np.sin(2*np.pi*f*14*t)*np.exp(-t/.035)*(f<700); x=x+.6*np.sin(2*np.pi*f*1.0025*t); return np.tanh(.8*x)*v*adsr(N,.004,.9,.25,.18,d)*.35
@memo
def marimba(n,d):
    f=440*2**((n-69)/12); N=int(.55*SR); t=np.arange(N)/SR; x=np.sin(2*np.pi*f*t)*np.exp(-t/.17)+.35*np.sin(2*np.pi*f*3.93*t)*np.exp(-t/.045)+.12*np.sin(2*np.pi*f*9.2*t)*np.exp(-t/.018)+.12*filt(NR.normal(size=N),900,3500)*np.exp(-t/.004); return x*env(N,.0006,.06)[:,0]*.6
def pad(n,d):
    x=supersaw(n,d,5,.14,1500,.25,.35,1.5,.8,1.); return x
def shaker(l=.045):
    n=int(.13*SR); t=np.arange(n)/SR; x=filt(NR.normal(size=n),4200,12500); return x/np.abs(x).max()*np.minimum(1,t/.012)*np.exp(-np.maximum(0,t-.014)/l)*env(n,.001,.02)[:,0]
def rim():
    n=int(.09*SR); t=np.arange(n)/SR; return (np.sin(2*np.pi*1720*t)*np.exp(-t/.012)+.7*np.sin(2*np.pi*830*t)*np.exp(-t/.018)+.3*filt(NR.normal(size=n),2000,8000)*np.exp(-t/.004))*env(n,.0004,.02)[:,0]
Fm=(29,(56,60,63,67)); Db=(25,(56,60,61,65)); Ab=(32,(55,60,63,67)); Eb=(27,(55,58,63,65)); CH=[Fm,Db,Ab,Eb,Fm,Db, Fm,Db,Eb]
# the riff keeps this rhythm all the way: (beat, length, step of the bar's four notes)
RT=[(0,.4,2),(.75,.4,3),(1.5,.4,1),(2.25,.4,2),(3,.4,0),(3.5,.4,1)]; TOP={29:(68,72,75,77),25:(68,70,73,77),32:(67,70,72,75),27:(67,70,75,77)}
LG1=[(0,.6,0),(1.5,.3,0),(1.75,.5,12),(2.75,.3,0),(3.25,.5,7)]                                            # before the drop
LG2=[(0,.4,0),(.75,.3,0),(1.,.45,12),(1.5,.25,0),(1.75,.3,7),(2.25,.5,0),(2.75,.25,12),(3.,.25,10),(3.25,.3,7),(3.5,.45,0)]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(24,0)
    K=kick(130,47,.15,.25,1.2); C=clap(); RM=rim()
    s.seq('kick',K,'x...x...x...x...',0,Z,1.,duck=True)
    s.seq('shaker',shaker,'o-xoo-xoo-xoo-xo',0,Z,.9,.25,swing=.12); s.seq('shaker',shaker,'xoxoxoxoxoxoxoxo',D,Z,.6,-.4,swing=.12)
    s.seq('rim',RM,'...x..x....x..x.',0,Z,.8,-.3,swing=.12); s.seq('clap',C,'....x.......x...',8,D,.75); s.seq('clap',C,'....x.......x..o',D,Z,1.)
    s.seq('hat',lambda:hat(.10,6500),'..x...x...x...x.',D,Z,.8,.2); s.seq('hat',lambda:hat(.03,7500),'..x...x...x...x.',0,D,.5,.2)
    for i,(r,ch) in enumerate(CH):
        b=4*i; up=b>=D; T=TOP[r]; low=r+12 if r<29 else r                                                  # keep the bass where a phone still plays it
        s.notes('log',logd,[(t,d,low+q,1. if k in(0,2) else .85) for k,(t,d,q) in enumerate(LG2 if up else LG1)],b)
        L=[(t,d,T[k],1. if t in(0,1.5,3) else .8) for t,d,k in RT]; s.notes('marimba',marimba,L,b,1.,-.2)
        s.notes('keys',epiano,[(.5,.9,list(ch),.9),(1.5,.35,list(ch),.65),(2.5,1.2,list(ch),.85)],b,1.,.12)
        if i>=4: s.notes('pad',pad,[(0,3.98,list(ch),.6 if not up else 1.)],b)                             # hinted at two bars before the drop
        if up: s.notes('marimba_up',marimba,[(t,d,n+12,v) for t,d,n,v in L],b,1.,.35)
    # one build, one drop. the beat stays under it
    s.add('fx',riser(8*s.b,350,7500),D-8,.45); s.seq('roll',RM,'o.o.o.o.oooooooo',D-4,D,.7,.1)
    for q,n in enumerate((41,41,44,44,48,48,53,53)): s.add('rolllog',logd(n,.2),D-2+q/4,.45+.06*q)             # the log drum climbs into it
    s.add('fx',crash(1.2),D,.55); s.add('fx',crash(.7),0,.18); s.add('sub',sub808(29,1.6,1.6,1.,1.),D,.9)
    return s
LEVEL=dict(kick=-18,shaker=-28,rim=-29,clap=-24,hat=-31,log=-14.5,keys=-21,marimba=-20.5,marimba_up=-24,pad=-29,roll=-31,rolllog=-22,fx=-28,sub=-22)
SPACE=dict(keys=(.18,.10),marimba=(.16,.14),marimba_up=(.2,.15),clap=(.15,0),rim=(.18,.08),pad=(.2,0),fx=(.2,0),log=(.04,0)); LOW=dict(keys=190,marimba=220,marimba_up=400,pad=250,shaker=3500,rim=400,clap=350,hat=5000,fx=300,roll=350,kick=35)
PUMP=(.22,.14); ROOM=(1.1,.75); MUSIC=1.4; FX=.80; MOTOR=.30
# ------------------------------------------------------------- the real sounds on top, out of the flight logs
OPEN=dict(A='oa',B='ob',C='oc',D='od',E='oe')
def effects(m):
    import lightshow as G; F=G.F; r=np.random.default_rng(3); ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),80.); g=np.zeros(len(ts)); rate=np.ones(len(ts)); LV=dict(oa=1.,ob=.45,oc=.5,od=.25,oe=.9,fall=.6,land=.4,hole=.85,mid=.5,tight=.5,off=1.,chain=.6,rain=.45,end=.25)
    C=[]; t0=0.
    for n,l,fn in G.MAP:
        if n[0]=='o' and n!='off' and n!=OPEN[V_]: continue
        d=next(q for q in F.shots if q.name==n).dur; C.append((n,t0,d,l,fn)); t0+=d
    assert abs(t0-DUR)<.02,t0
    for n,a,d,l,fn in C:
        L=G.L[l]; q=(ts>=a-1e-6)&(ts<a+d); u=ts[q]-a; T=np.array([fn(x) for x in u]); sp=(fn(d)-fn(0))/d
        alive=np.array([1-np.mean(L.lost<=x) for x in T]); one=n in('oa','off','hole'); i0=0 if n in('oa','off') else 1
        R=np.stack([np.interp(T,np.arange(L.n)*L.dt,L.r[:,i0,k]) for k in range(4)],1); rps[q]=np.maximum(R,1.) if n in('oa','off') else 80+r.normal(0,1.5,4)
        g[q]=LV[n]*(1. if one else .35+.65*alive)*np.clip(u/.05+(a==0),0,1)*np.clip((d-u)/.05,0,1); rate[q]=np.clip(sp,.35,1.) if n!='oa' else .6
        inv=lambda x:a+np.interp(x,[fn(y) for y in np.linspace(0,d,200)],np.linspace(0,d,200)); lo,hi=fn(0),fn(d)
        if n in('tight','oe'): m.whoosh(a+.70,.55,-8,-.5,.5); continue
        ev=[(inv(h[0]),'h',i) for i,h in enumerate(L.h) if lo<=h[0]<hi]+[(inv(x),'g',i) for i,x in enumerate(L.td) if lo<=x<hi]; last={'h':-9,'g':-9}; many=len(ev)>25
        for t,k,i in sorted(ev):
            gap=.075 if many else .03
            if t-last[k]<gap: continue
            last[k]=t; p=float(np.clip((L.pos(i,L.td[i]).x if k=='g' else L.h[i][4].x)/5,-.8,.8)); near=dict(land=.8,rain=.6,od=.8,oc=.75,end=.45,mid=.75,fall=.85,hole=.8,chain=.9).get(n,.35); v=near*(.55 if many else .8)*r.uniform(.75,1.1); st=(-4 if sp<.7 else 0)+r.uniform(-2,3)
            if k=='h': m.hit('drone',t,v,p,st,.3,duck=not many)
            else: m.play('hits/'+m.pick('plate_heavy_00?'),t,v*.45,p,-3+st*.3,send=.3); m.play('hits/'+m.pick('metal_medium_00?'),t+.004,v*.28,p,st,send=.3); m.play('hits/footstep_concrete_00%d'%r.integers(5),t,v*.6,p,-6,send=.2)
    m.motors(ts,rps,rate,g)
    st={n:a for n,a,d,l,fn in C}
    # the switch off: a small click and the motors die
    for n in ('oa','off'):
        if n in st: fn=next(c[4] for c in C if c[0]==n); x=st[n]+max(0,(1.5-fn(0))/((fn(1)-fn(0)))); m.play('hits/metalclick',x,.5,0,-3,send=.3); m.play('hits/perc_snap2',x,.3,0,-6,send=.3)
    if 'ob' in st: m.play('hits/metalclick',.6,.35,0,-3,send=.4)
    m.whoosh(st['fall']+.05,.4,-3); m.whoosh(st['hole']+1.55,.6,-7,.2,-.2); m.whoosh(st['mid']+.7,.4,-2,.5,-.5); m.whoosh(st['chain']-.02,.6,-6); m.hit('card',DROP,.55); m.whoosh(st['end']+1.3,.45,-6,-.4,.3); m.whoosh(DUR-.12,.3,1)
