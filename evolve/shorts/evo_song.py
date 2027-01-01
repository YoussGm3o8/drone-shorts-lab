"""The evolving drones short. One song for the five versions, 120 bpm, one drop: the race at 14.0.
FEEL: a sunny day where something silly keeps getting better. STYLE: tropical house.
BAND: steel drum riff, wooden marimba answers, electric piano on the offbeats, claps and finger snaps, round deep bass, shaker, a breathy flute lead after the drop.
10 and a half bars, G major (G D Em C, twice, drop on C G D, half a bar of D). The end runs into frame 0.
EVO_V=A python3 kit.py make evo_song.py out     the letter picks the opening the real sounds follow, the song stays the same"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit')); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from dronesound import *; from synth import *; from kit import track
DUR=21.0; DROP=14.0; BEATS=42; NR=np.random.default_rng(100); V_=os.environ.get('EVO_V','A')
_c={}
def memo(f):
    def g(n,d): k=(f.__name__,n,round(d,3)); _c[k]=_c[k] if k in _c else f(n,d); return _c[k]
    return g
@memo
def marimba(n,d):
    f=440*2**((n-69)/12); N=int(.7*SR); t=np.arange(N)/SR; x=np.sin(2*np.pi*f*t)*np.exp(-t/.24)+.30*np.sin(2*np.pi*f*4.0*t)*np.exp(-t/.05)+.08*np.sin(2*np.pi*f*9.1*t)*np.exp(-t/.018)+.10*filt(NR.normal(size=N),700,2800)*np.exp(-t/.004); return x*env(N,.0008,.08)[:,0]*.6
@memo
def plk(n,d):
    """a short bright synth pluck whose filter closes fast"""
    f=440*2**((n-69)/12); N=int(.42*SR); t=np.arange(N)/SR; x=sum(np.sin(2*np.pi*f*k*t+k)*np.exp(-t*(3+2.6*k))/k for k in range(1,12))+sum(np.sin(2*np.pi*f*1.006*k*t+2*k)*np.exp(-t*(3+3*k))/k for k in range(1,8)); return np.tanh(.7*x)*env(N,.0015,.08)[:,0]*.45
@memo
def bass(n,d):
    f=440*2**((n-69)/12); N=int((d+.06)*SR); t=np.arange(N)/SR; x=np.sin(2*np.pi*f*t)+.42*np.sin(4*np.pi*f*t)*np.exp(-t/.25)+.16*np.sin(6*np.pi*f*t)*np.exp(-t/.10); return np.tanh(1.3*x)*adsr(N,.006,.4,.75,.05,d)*.6
@memo
def flute(n,d):
    f=440*2**((n-69)/12); N=int((d+.14)*SR); t=np.arange(N)/SR; v=.0045*np.sin(2*np.pi*5.3*t)*np.clip((t-.12)/.15,0,1); p=2*np.pi*np.cumsum(f*(1+v)*(1-.03*np.exp(-t/.02)))/SR; x=np.sin(p)+.32*np.sin(2*p+.3)+.10*np.sin(3*p)+.18*filt(NR.normal(size=N),f*.8,min(9000,f*3))*(.35+np.exp(-t/.05)); return x*adsr(N,.022,.3,.8,.10,d)*.42
@memo
def chord(n,d):
    """a soft electric piano, struck and left to ring"""
    f=440*2**((n-69)/12); N=int((d+.10)*SR); t=np.arange(N)/SR; m=1.1*np.exp(-t/.35)+.15; x=np.sin(2*np.pi*f*t+m*np.sin(2*np.pi*f*t))+.10*np.sin(2*np.pi*f*7*t)*np.exp(-t/.06); return x*np.exp(-t/2.2)*adsr(N,.004,.5,.85,.10,d)*.4
@memo
def pan(n,d):
    """a steel drum: a bright octave and twelfth that swell just after the strike"""
    f=440*2**((n-69)/12); N=int(.75*SR); t=np.arange(N)/SR; x=np.sin(2*np.pi*f*t)*np.exp(-t/.26)+.75*np.sin(2*np.pi*f*2.003*t+.4)*np.exp(-t/.20)*(1-np.exp(-t/.012))+.35*np.sin(2*np.pi*f*3.01*t)*np.exp(-t/.10)*(1-np.exp(-t/.008))+.12*np.sin(2*np.pi*f*4.05*t)*np.exp(-t/.05); return x*env(N,.0012,.08)[:,0]*.45
def shaker(l=.04):
    n=int(.12*SR); t=np.arange(n)/SR; x=filt(NR.normal(size=n),5000,13000); return x/np.abs(x).max()*np.minimum(1,t/.010)*np.exp(-np.maximum(0,t-.012)/l)*env(n,.001,.02)[:,0]
def snap():
    n=int(.12*SR); t=np.arange(n)/SR; return (filt(NR.normal(size=n),1500,4200)*np.exp(-t/.016)+.5*np.sin(2*np.pi*2100*t)*np.exp(-t/.010))*env(n,.0004,.02)[:,0]
G=(43,(59,62,67,71)); D_=(38,(57,62,66,69)); Em=(40,(59,64,67,71)); C=(36,(60,64,67,72)); CH=[G,D_,Em,C,G,D_,Em, C,G,D_,D_]
# the riff: (beat, step into the bar's notes). same rhythm all the way
RT=[(0,2),(.75,3),(1.5,1),(2,2),(2.75,4),(3.5,3)]; TOP={43:(67,71,74,79,83),38:(66,69,74,78,81),40:(67,71,76,79,83),36:(67,72,76,79,84)}
LEAD={7:[(0,.7,79),(.75,.6,76),(1.5,.9,79),(2.5,.45,81),(3,.9,83)],8:[(0,.7,83),(.75,.6,81),(1.5,.9,79),(2.5,.45,76),(3,.9,74)],9:[(0,.7,78),(.75,.6,76),(1.5,.9,74),(2.5,.45,78),(3,.9,81)],10:[(0,.7,81),(.75,1.1,78)]}
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(28,0)
    K=kick(125,46,.16,.28,1.1); CL=clap(); SN=snap()
    s.seq('kick',K,'x...x...x...x...',0,Z,1.,duck=True)
    s.seq('shaker',shaker,'o.xoo.xoo.xoo.xo',0,Z,.9,.3,swing=.08); s.seq('snap',SN,'....x.......x...',0,D,.9,-.15); s.seq('clap',CL,'....x.......x...',D,Z,1.)
    s.seq('snap',SN,'....x.......x..o',D,Z,.7,-.3); s.seq('hat',lambda:hat(.09,7000),'..x...x...x...x.',D,Z,.85,.2); s.seq('hat',lambda:hat(.03,8000),'..x...x...x...x.',12,D,.6,.2)
    for i,(r,ch) in enumerate(CH):
        b=4*i; up=b>=D; L=2 if i==10 else 4; T=TOP[r]; lo=r if r>=38 else r
        bs=[(0,.55,0,1.),(.75,.4,0,.8),(1.5,.45,12,.85),(2.5,.45,0,.95),(3.25,.5,7,.85)] if not up else [(0,.45,0,1.),(.5,.3,12,.7),(.75,.45,0,.9),(1.5,.45,12,.9),(2.,.3,0,.8),(2.5,.45,0,1.),(3.,.3,12,.8),(3.25,.5,7,.9)]
        s.notes('bass',bass,[(t,d,lo+q,v) for t,d,q,v in bs if t<L],b)
        s.notes('marimba',pan,[(t,.4,T[k],1. if t in(0,2) else .8) for t,k in RT if t<L],b,1.,-.18)
        if b>=8: s.notes('pluck',marimba,[(t,.3,ch[q%4],v) for q,(t,v) in enumerate(((.25,.7),(1.,1.),(1.25,.6),(2.25,.8),(3.,1.),(3.75,.7))) if t<L],b,.8 if not up else 1.,.35)
        s.notes('chord',chord,[(q,.42,list(ch),v*(.75 if b<8 else .85 if not up else 1.)) for q,v in ((.5,1.),(1.5,.8),(2.5,1.),(3.5,.8)) if q<L],b)
        if up: s.notes('marimba_up',marimba,[(t,.4,T[k]+12,.8) for t,k in RT if t<L],b,1.,.35); s.notes('flute',flute,LEAD[i],b,1.,.05)
    s.notes('flute',flute,[(3,.45,79),(3.5,.45,81)],24,.5,.05)       # a hint of it just before
    s.add('fx',riser(8*s.b,400,8000),D-8,.42); s.seq('roll',SN,'o...o...o.o.oooo',D-4,D,.7,.1); s.add('fx',crash(1.4),D,.5); s.add('fx',crash(.7),0,.15); s.add('sub',sub808(36,1.2,1.2,1.,1.),D,.8)
    return s
LEVEL=dict(kick=-18.5,shaker=-30,snap=-27,clap=-24,hat=-31,bass=-16,marimba=-19,marimba_up=-24.5,pluck=-24.5,chord=-23,flute=-22.5,roll=-32,fx=-29,sub=-23)
SPACE=dict(marimba=(.20,.14),marimba_up=(.25,.18),pluck=(.25,.2),chord=(.2,0),flute=(.25,.18),clap=(.18,0),snap=(.22,.05),fx=(.2,0)); LOW=dict(marimba=220,marimba_up=450,pluck=350,chord=200,flute=400,shaker=4000,snap=600,clap=350,hat=6000,fx=300,roll=600,kick=35)
PUMP=(.34,.16); ROOM=(1.0,.7); MUSIC=1.4; FX=.80; MOTOR=.30
# ------------------------------------------------------------- the real sounds on top, on the picture's own times
OPEN=dict(A='oa',B='ob',C='oc',D='od',E='oe'); NF=[('chaos',60),('keep',45),('copy',60),('fam',60),('line',75),('win',45),('race',75),('fin',60),('why',75)]
def effects(m):
    r=np.random.default_rng(3); ts=np.arange(0,DUR,.01); g=np.zeros(len(ts)); rate=np.ones(len(ts)); rps=np.full((len(ts),4),330.)+r.normal(0,6,4); st={}; a=0.
    #           loudness, pitch of the motors in each shot
    LV=dict(oa=(.9,.75),ob=(.55,.6),oc=(.5,.6),od=(.55,.7),oe=(0,1),chaos=(.7,.75),keep=(.55,.8),copy=(0,1),fam=(0,1),line=(.35,.6),win=(.5,.65),race=(1.,1.),fin=(.9,.9),why=(.4,.6))
    for n,k in [(OPEN[V_],75)]+NF:
        d=k/30; st[n]=a; q=(ts>=a-1e-6)&(ts<a+d); u=ts[q]-a; v,p=LV[n]; e=np.ones(len(u)); w=np.full(len(u),p)
        if n=='keep': e=np.clip(1-u/1.1,0,1)
        if n=='oc': w=.6+.45*np.clip((u-1.45)/.3,0,1); e=1+1.*np.clip((u-1.45)/.3,0,1)
        if n=='od': e=np.clip((u-.3)/.8,0,1)
        if n=='fin': w=.9-.5*np.clip((u-.2)/1.2,0,1); e=1-.7*np.clip((u-.4)/1.,0,1)
        if n=='race': e=.7+.3*np.clip(u/.4,0,1)
        if n=='why': e=e
        g[q]=v*e*np.clip(u/.05+(a==0),0,1)*np.clip((d-u)/.05,0,1); rate[q]=w; a+=d
    assert abs(a-DUR)<.02,a
    m.motors(ts,rps,rate,g)
    S=lambda n:st[n]
    # the ones that flip over: 4 thumps in the sand
    for t,v,p in ((.18,.9,.3),(.31,.6,-.5),(.52,.7,.1),(.66,.5,.6)): m.hit('drone',S('chaos')+t,v*.8,p,r.uniform(-3,2),.25); m.play('hits/footstep_concrete_00%d'%r.integers(5),S('chaos')+t+.05,v*.5,p,-7,send=.2)
    if 'oa' in st:
        for t,v,p in ((.32,.6,-.3),(.5,.7,.4)): m.hit('drone',t,v*.7,p,r.uniform(-3,2),.25)
    for q in np.sort(r.uniform(.2,.75,7)): m.whoosh(S('keep')+q,.28,r.uniform(-4,2),r.uniform(-.6,.6),r.uniform(-.6,.6))
    def pops(a0,dt,n,t0):
        for j in range(n): m.play('hits/perc_snap2',a0+t0+j*dt,.30,-.5+1.*(j%3)/2,-2+j*.7,send=.3); m.whoosh(a0+t0+j*dt-.02,.14,3,0,.2)
    pops(S('copy'),.15,8,.15)
    if 'oe' in st: pops(0,.9,2,.35) if False else pops(0,.55,3,.35)
    for t in (.42,.84,1.16,1.5): m.whoosh(S('fam')+t-.02,.32,1,-.4,.4); m.play('hits/perc_snap2',S('fam')+t+.05,.25,0,-4,send=.3)
    m.whoosh(S('win')+.05,.5,-3); m.whoosh(DROP-.05,.8,-4,-.3,.5); m.whoosh(DROP+.35,.6,-1,.5,-.5)
    if 'oc' in st: m.whoosh(1.5,.7,-2,-.2,.4)
    if 'ob' in st: m.whoosh(.05,.35,-4)
    m.whoosh(S('fin')+.35,.55,-7,.5,-.3); m.hit('card',S('fin')+1.05,.55); 
    for j in range(4): m.play('hits/metalclick',S('why')+.1+.4*j,.42,-.3+.2*j,-2-j,send=.3); m.play('hits/perc_snap2',S('why')+.12+.4*j,.35,.2,-6-j,send=.3)
    m.whoosh(DUR-.14,.32,1)
