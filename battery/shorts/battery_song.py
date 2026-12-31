"""The five batteries short. One song, one tempo (102.86), one drop: number 3 touching down at 18.67.
FEEL: a warm summer evening on a roof that turns into a long night, calm but counting down. STYLE: 80s synthwave.
BAND: rolling analog bass, gated drums, glassy electric piano bells, wide string machine pad, a slow arpeggio, a singing saw lead that only comes on the drop (hinted at in the build).
9 bars in D minor. The last two beats lead back into frame 0, so it goes round.
All five versions share it from the first frame to the last, only the sounds of the first 3 seconds differ (VER)."""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); VER=os.environ.get('VER','A'); DUR=21.; DROP=18.667; BEATS=36; NR=np.random.default_rng(5)
# ------------------------------------------------------------- the band
def gated():
    """a big snare in a big room, and somebody shuts the door"""
    s=snare(178,.15,.8,.9); s=np.pad(s,(0,int(.42*SR))); n=len(s); t=np.arange(n)/SR; r=NR.normal(size=(n,2)); r=filt(r,350,6500); g=np.where(t<.20,1-.35*t/.2,.65*np.exp(-(t-.20)/.018))*np.minimum(1,t/.004); x=np.stack([s,s],1)/np.abs(s).max()+r/r.std()*.13*g[:,None]; return x/np.abs(x).max()
def tom(f):
    n=int(.42*SR); t=np.arange(n)/SR; p=2*np.pi*np.cumsum(f*(1+.55*np.exp(-t/.035)))/SR; x=np.sin(p)*np.exp(-t/.16)+.25*filt(NR.normal(size=n),300,3000)*np.exp(-t/.03); r=filt(NR.normal(size=n),200,3000); x=x+r/r.std()*.06*np.where(t<.22,1,np.exp(-(t-.22)/.02)); return x/np.abs(x).max()
def abass(n,d,fc=700):
    """two saws and a square an octave down through a filter that closes"""
    f=440*2**((n-69)/12); N=int((d+.03)*SR); t=np.arange(N)/SR; x=saw(np.full(N,f))+saw(np.full(N,f*1.006),.4)+.9*np.sign(np.sin(np.pi*f*t)); x=sweep(x,fc*(.45+1.4*np.exp(-t/.07)),1.6) if 0 else filt(x,None,fc)+.5*filt(x,None,fc*2.4)*np.exp(-t/.05); return np.tanh(.8*x)*adsr(N,.003,.20,.65,.03,d)+.35*np.sin(2*np.pi*f*t)*adsr(N,.003,.4,.8,.03,d)
def dx(n,d):
    """glassy electric piano, two sine pairs"""
    f=440*2**((n-69)/12); N=int((d+.5)*SR); t=np.arange(N)/SR; a=np.sin(2*np.pi*f*t+1.1*np.exp(-t/.5)*np.sin(2*np.pi*f*t)); b=np.sin(2*np.pi*f*1.003*t+.9*np.exp(-t/.05)*np.sin(2*np.pi*f*14*t)); x=(a+.7*b)*np.exp(-t/.7)*adsr(N,.002,1.,1.,.35,d); return np.stack([x*(1+.18*np.sin(2*np.pi*4.6*t)),x*(1-.18*np.sin(2*np.pi*4.6*t))],1)*.4
def strings(n,d,fc=2200): return supersaw(n,d,5,.13,fc,.22,.5,1.,.9,1.)
def arp(n,d,fc=1500): return pluck(n,d,fc,3.,.14,2,.06)
def solo(n,d): return lead(n,d,3800,1.5,.14,.16)
# ------------------------------------------------------------- the song
Dm,Bb,F_,C_,Gm,A_=(26,(57,62,65)),(22,(58,62,65)),(29,(57,60,65)),(24,(55,60,64)),(31,(58,62,67)),(33,(57,61,64))
CH=[Dm,Bb,F_,C_,Dm,Bb,Gm,A_,Dm]
RF=[(0,.7),(.75,.7),(1.5,1.2),(3,.45),(3.5,.45)]                       # the bells keep this rhythm all the way
TN={26:[77,76,74,69,74],22:[74,77,74,70,74],29:[72,76,77,72,74],24:[76,74,72,67,72],31:[74,77,79,74,77],33:[76,73,76,79,76]}
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,36; assert (D,s.first)==(32,0),(D,s.first)
    K=kick(150,50,.17,.55,1.5); SN=gated(); T=[tom(f) for f in (190,150,118,92)]
    s.seq('kick',K,'x...x...x...x...',0,Z,1.,duck=True); s.seq('snare',SN,'....x.......x...',0,Z,.9)
    s.seq('hats',lambda:hat(.022),'x.xxx.xxx.xxx.xx',0,D,.35,.2); s.seq('hats',lambda:hat(.022),'xxxxxxxxxxxxxxxx',D,Z,.4,.2); s.seq('open',lambda:hat(.14,6000),'..x...x...x...x.',16,Z,.5,-.2)
    for i,(r,ch) in enumerate(CH):
        b=4*i; up=b>=D; r=r+12 if r<30 else r
        fc=620 if i<4 else 800 if i<6 else 1000 if i<8 else 1500
        for q in range(8): s.add('bass',abass(r+(12 if q%2 else 0),.27,fc),b+q/2,.95 if q%2==0 else .75)
        s.notes('bells',dx,[(t,d,n,1. if k in(0,2) else .8) for k,((t,d),n) in enumerate(zip(RF,TN[CH[i][0]])) if not(up and t>2)],b)
        s.notes('pad',lambda n,d:strings(n,d,1500 if i<4 else 2400 if i<8 else 4200),[(0,3.9 if not up else 1.9,list(ch),1.)],b)
        if i>=2:
            L=list(ch)+[ch[0]+12]; P=[0,1,2,3,2,1,2,3,0,1,2,3,2,3,1,2]
            for q in range(16 if not up else 8): s.add('arp',arp(L[P[q]]+12,.13,1100+170*i),b+q/4,.8 if q%4 else 1.,.35*(-1)**q)
    # the way home, last two beats: Bb and C under the riff, then frame 0 is D minor again
    s.notes('pad',lambda n,d:strings(n,d,4200),[(2,.95,[58,62,65],1.),(3,.95,[60,64,67],1.)],D); s.notes('bells',dx,[(2,.45,74),(2.5,.45,77),(3,.45,76),(3.5,.45,72)],D)
    # one build, one drop, the beat goes on under it
    s.notes('hint',lambda n,d:lead(n,d,1300,1.2,.2,.1),[(0,1.9,69),(2,1.9,70),(4,1.9,73),(6,1.7,76)],24)
    s.notes('lead',solo,[(0,.72,81),(.75,.72,79),(1.5,.45,77),(2,.95,77),(3,.45,76),(3.5,.45,72)],D)
    s.notes('lead8',lambda n,d:solo(n-12,d),[(0,.72,81),(.75,.72,79),(1.5,.45,77),(2,.95,77),(3,.45,76),(3.5,.45,72)],D,1.,.3)
    s.add('fx',riser(8*s.b,300,8000),24,.4)
    for q,(k,g) in enumerate(((0,.7),(0,.6),(1,.7),(1,.65),(2,.8),(2,.75),(3,.9),(3,1.))): s.add('toms',T[k],D-2+q/4,g,-.5+k*.33)
    for q,k in enumerate((0,1,2,3)): s.add('toms',T[k],Z-1+q/4,.55,-.5+k*.33)
    s.add('fx',crash(1.5),D,.55); s.add('fx',crash(.8),0,.25); return s
LEVEL=dict(kick=-16,snare=-18.5,hats=-31,open=-33,bass=-17,bells=-20.5,pad=-24,arp=-26,hint=-28,lead=-18.5,lead8=-24,toms=-21,fx=-28)
SPACE=dict(bells=(.22,.18),pad=(.25,0),arp=(.15,.25),lead=(.25,.25),lead8=(.2,0),hint=(.3,.1),toms=(.12,0),fx=(.2,0),snare=(.05,0)); LOW=dict(bells=250,pad=220,arp=350,lead=300,lead8=250,hint=300,hats=5000,open=4000,toms=70,fx=300,snare=130)
PUMP=(.30,.20); ROOM=(.6,.8); MUSIC=1.35; FX=.9; MOTOR=.22
# ------------------------------------------------------------- the real sounds on top
def effects(m):
    L=[np.load(f'{HERE}/data/b{n}.npz') for n in range(1,6)]; r0=[float(np.median(l['rps'][(l['t']>20)&(l['t']<60)].mean(1))) for l in L]
    ts=np.arange(0,DUR,.01)
    def five(n,on):                 # propeller speed of drone n over the film, how loud
        rp=np.full((len(ts),4),r0[n-1])*(1+.006*np.sin(ts[:,None]*[7.,9.1,6.2,8.3]+n)); g=np.zeros(len(ts))
        for a,b,v0,v1 in on: q=(ts>=a)&(ts<b); g[q]=np.linspace(v0,v1,q.sum())
        g=np.convolve(np.pad(g,6,'edge'),np.ones(13)/13,'valid'); return rp,g
    first=3. if VER in 'ABC' else (3. if VER=='D' else 2.2)
    op={'A':[(0,3,.55,.55)]*5,'B':[(0,3,.2,.2),(0,0,0,0),(0,3,.2,.2),(0,0,0,0),(0,3,.9,1.)],'C':[(0,3,.5,.6),(0,3,.8,.8)]+[(0,0,0,0)]*3,'D':[(0,3,0,0)]*5,'E':[(0,1.8,.0,.0),(1.8,3,.5,.5),(0,3,.35,.6),(1.8,3,.5,.5),(1.8,3,.3,.5)]}[VER]
    EV={1:[(3,5.2,.7,.35),(5.2,8,.5,.5),(8,9.8,.2,.2),(9.8,11.5,.9,.6)],2:[(3,5.2,.7,.6),(5.2,8,.5,.5),(8,9.8,.2,.2),(9.8,12,.4,.4),(12,13.8,1.,1.),(13.8,14.95,.7,.6)],3:[(3,5.2,.7,.7),(5.2,8,.5,.5),(8,9.8,.2,.2),(9.8,12,.6,.6),(12,13.8,.2,.2),(13.8,16.5,.6,.6),(16.5,18.67,.9,.8)],4:[(3,5.2,.6,.7),(5.2,8,.5,.5),(8,9.8,.2,.2),(9.8,12,.4,.4),(12,13.8,.2,.2),(13.8,16.05,.6,.6)],5:[(3,5.2,.35,.7),(5.2,7.55,.5,.6)]}
    for n in range(1,6): rp,g=five(n,[op[n-1]]+EV[n]); m.motors(ts,rp,np.ones(len(ts)),g*.62)
    # the city far below, cars that go quiet as the night gets on
    r=np.random.default_rng(6); t=np.arange(m.n)/SR; x=filt(r.normal(size=(m.n,2)),60,420); m.b['amb'][:m.n]+=x/x.std()*.022*np.interp(t,[0,5,12,20,21],[1,1,.6,.5,1])[:,None]
    # camera, clock, lights
    m.whoosh(3.05,.45,-2,.6,-.6); m.whoosh(5.25,.4,0,-.5,.5)
    for a,b,n in ((5.3,7.35,22),(9.85,11.1,13),(12.05,13.6,14),(13.85,14.7,9),(16.6,17.6,8)):               # the clock runs
        for q in range(n): u=q/n; m.play('hits/metalclick',a+(b-a)*u,.075+.03*(q%2),.35*(-1)**q,7 if q%2 else 4,hi=9000)
    m.play('hits/metallatch',6.42,.35,-.3,3); m.add(bell(86,.2,2.,.5,.15),6.44,.07,0,'fx',.3)                  # string lights
    # touching down on wood, each a bit heavier
    for q,(a,g,st,p) in enumerate(((7.55,.62,-3,.4),(11.5,.45,2,-.4),(14.95,.5,0,-.25),(16.05,.55,-2,.25),(DROP,.7,-1,0.))): m.play('hits/plank_medium_000',a,g,p,st); m.play('hits/generic_light_001',a+.05,g*.5,p,-1); m.play('hits/generic_light_003',a+.17,g*.22,p,1)
    # the empty one beeps, and so does the last one before it goes
    for a,p in ((10.3,-.3),(10.7,-.3),(11.1,-.3),(14.2,-.2),(14.55,-.2),(17.2,0),(17.55,0),(17.9,0),(18.25,0)): n=int(.09*SR); u=np.arange(n)/SR; m.add(np.sin(2*np.pi*2350*u)*env(n,.004,.02)[:,0],a,.045,p,'fx',.12)
    # the bear breathes in its sleep
    def snore(a,g,d=.75):
        n=int(d*SR); u=np.arange(n)/SR; v=np.sin(np.pi*u/d)**1.5; x=filt(r.normal(size=n),180,900)*(.45+.55*np.sign(np.sin(2*np.pi*(34-9*u/d)*u)).clip(0,1)); m.add(filt(x/x.std(),120,1100)*v,a,g*.11,-.1,'fx',.12)
    for a in (14.0,15.5,17.0): snore(a,.8)
    m.play('hits/cloth3',12.35,.3,.2); m.whoosh(19.5,.35,-2,-.4,.5)
    # the first three seconds
    if VER=='A': m.whoosh(.35,.6,-3,-.5,.5); m.whoosh(.75,.35,2,.5,-.4)
    if VER=='B': m.whoosh(.35,.7,-6,.1,.3); m.hit('drone',.0,.18,.1,-3)
    if VER=='C': m.whoosh(.3,.45,1,.2,.5); m.play('hits/perc_snap',.05,.35,-.3); m.play('hits/perc_snap2',.72,.45,.3,2)
    if VER=='D': m.play('hits/plank_medium_000',1.08,.55,.1,3); m.play('hits/metallatch',1.12,.6,.1,-2); m.play('hits/cloth2',1.45,.35,-.1); m.whoosh(.45,.3,2,-.2,.2)
    if VER=='E':
        snore(.15,1.2,.9); snore(1.25,1.,.5); n=int(1.15*SR); u=np.arange(n)/SR; f=500+2600*(u/1.15)**1.6; x=np.sin(2*np.pi*np.cumsum(f*(1+.25*np.sign(np.sin(2*np.pi*17*u))))/SR)+.6*filt(r.normal(size=n),900,6000); m.add(x*np.sin(np.pi*u/1.15)**.6,1.82,.055,0,'fx',.1); m.whoosh(2.9,.4,2,.4,-.4)
