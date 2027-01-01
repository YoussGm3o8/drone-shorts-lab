"""The drone FPS short. One song, one tempo (150), one drop: the ball hitting the drone at 30 FPS, 12.8 s. The same song under all five openings.
FEEL: a boss level somebody keeps losing, then beats. STYLE: eight bit console music from the late eighties.
BAND: two square wave leads (thin and fat), a triangle bass that walks in octaves, one channel of fast broken chords, noise drums. Nothing else, no drone lead.
12 bars. A minor while it loses, C major from the drop on. 5 looks a second is an eighth note here and 10 a sixteenth, so the ticks of the flight controller play along.
python3 kit.py make fps_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit'))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=.4; BEATS=48; DUR=BEATS*BT; DROP=32*BT; OPENING=os.environ.get('OPENING','A'); NR=np.random.default_rng(8)
f_=lambda n:440*2**((n-69)/12); _c={}
def memo(f):
    def g(*a): k=(f.__name__,)+tuple(a); _c[k]=_c[k] if k in _c else f(*a); return _c[k]
    return g
def pulse(f,duty,n,h=40):
    """a pulse wave with no fold over: sum of its harmonics"""
    t=np.arange(n)/SR; ph=2*np.pi*np.cumsum(np.broadcast_to(f,(n,)))/SR; x=np.zeros(n); top=float(np.max(f))
    for k in range(1,h+1):
        if k*top>15000: break
        x+=np.sin(k*np.pi*duty)/k*np.cos(k*ph)
    return x*1.1
def steps(e,q=15): return np.round(e*q)/q                # volume in sixteen steps, like the chip
@memo
def leadA(n,d):
    m=int((d+.03)*SR); t=np.arange(m)/SR; f=f_(n)*(1+.006*np.sin(2*np.pi*6.5*t)*np.clip((t-.18)/.1,0,1)); e=np.where(t<.03,1,.55+.45*np.exp(-(t-.03)/.12)); return pulse(f,.25,m)*steps(e)*env(m,.002,.02)[:,0]
@memo
def leadB(n,d):
    m=int((d+.02)*SR); t=np.arange(m)/SR; return pulse(f_(n)*1.003,.125,m)*steps(np.exp(-t/.16))*env(m,.002,.02)[:,0]
@memo
def arp(ch,d):
    """one channel plays a whole chord by running through it, 50 notes a second"""
    m=int(d*SR); i=(np.arange(m)/SR*50).astype(int)%len(ch); f=f_(np.array(ch,float))[i]; t=np.arange(m)/SR; return pulse(f,.5,m,24)*steps(np.exp(-t/.10))*env(m,.002,.015)[:,0]
@memo
def tri(n,d):
    m=int((d+.01)*SR); p=(f_(n)*np.arange(m)/SR)%1; x=4*np.abs(p-.5)-1; x=.65*x+.35*np.round(x*7.5)/7.5; return x*env(m,.003,.012)[:,0]
def noise(d,rate,dec,seed=1):
    """the chip's noise: a new random value RATE times a second"""
    m=int(d*SR); r=np.random.default_rng(seed).choice([-1.,1.],m); i=(np.arange(m)*rate/SR).astype(int); return filt(r[i],120,13000)*steps(np.exp(-np.arange(m)/SR/dec))*env(m,.001,.01)[:,0]
def bd():
    m=int(.16*SR); t=np.arange(m)/SR; p=np.cumsum(52+210*np.exp(-t/.022))/SR%1; return (4*np.abs(p-.5)-1)*np.exp(-t/.075)*env(m,.001,.02)[:,0]+.25*np.pad(noise(.02,9000,.006),(0,m-int(.02*SR)))
def sd():
    a=noise(.15,11000,.045,2); t=np.arange(len(a))/SR; return a*.8+.6*np.sin(2*np.pi*np.cumsum(180+120*np.exp(-t/.02))/SR)*np.exp(-t/.04)
def rise(d,a,b):
    """the jump sound: a square sliding up"""
    m=int(d*SR); u=np.linspace(0,1,m); return pulse(f_(a+(b-a)*u),.25,m)*env(m,.005,.03)[:,0]
Am,F_,C_,G_,Dm,E7=(57,60,64),(53,57,60),(55,60,64),(55,59,62),(50,57,65),(52,56,62)
CH=[Am,F_,Dm,E7, Am,F_,Dm,E7, C_,G_,F_,E7]; RT=[33,29,38,28, 33,29,38,28, 36,31,29,28]       # the last E7 leads back to the first bar
#   the tune: (beat in the bar, length, note). bars 0 to 7 circle around and keep falling back down, from the drop it climbs
HK=[[(0,.45,69),(.5,.2,72),(.75,.45,76),(1.5,.45,74),(2,.2,72),(2.25,.2,71),(2.5,1.2,69)],
    [(0,.45,69),(.5,.2,72),(.75,.45,77),(1.5,.45,76),(2,.2,74),(2.25,.2,72),(2.5,1.2,72)],
    [(0,.45,74),(.5,.2,77),(.75,.45,81),(1.5,.45,79),(2,.2,77),(2.25,.2,76),(2.5,1.2,74)],
    [(0,.45,76),(.5,.2,74),(.75,.45,71),(1.5,.45,68),(2,.2,71),(2.25,.2,74),(2.5,1.2,76)]]
WIN=[[(0,.7,84),(.75,.2,79),(1,.45,76),(1.5,.7,79),(2.25,.2,81),(2.5,.45,83),(3,.9,84)],
     [(0,.7,83),(.75,.2,79),(1,.45,74),(1.5,.7,79),(2.25,.2,81),(2.5,.45,83),(3,.9,86)],
     [(0,.7,84),(.75,.2,81),(1,.45,77),(1.5,.7,81),(2.25,.2,84),(2.5,.45,86),(3,.9,88)],
     [(0,.45,86),(.5,.45,84),(1,.45,83),(1.5,.45,80),(2,.45,76),(2.5,.45,74),(3,.45,71),(3.5,.4,68)]]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,BEATS; assert (D,s.first)==(32,0),(D,s.first); K,S=bd(),sd(); H=noise(.03,30000,.010,3); HO=noise(.12,30000,.045,4); TM=lambda f:np.sin(2*np.pi*np.cumsum(f*(.6+.9*np.exp(-np.arange(int(.12*SR))/SR/.03)))/SR)*np.exp(-np.arange(int(.12*SR))/SR/.05)
    s.seq('kick',K,'x.....x.x.......',0,D-4,1.,duck=True); s.seq('kick',K,'x...x...x.x.x.x.',D-4,D,.9,duck=True); s.seq('kick',K,'x...x...x...x...',D,Z,1.,duck=True)
    s.seq('snare',S,'....x.......x...',0,D-4,1.); s.seq('snare',S,'....x.......x..x',D,Z,1.); s.seq('roll',S,'x...x...x.x.xxxx',D-4,D,.7); s.seq('roll',S,'..xx',Z-1,Z,.5)
    s.seq('hat',H,'x.x.x.x.x.x.x.x.',0,16,.8,.25); s.seq('hat',H,'x.xxx.xxx.xxx.xx',16,D,.8,.25); s.seq('hat',H,'x.xxx.xxx.xxx.xx',D,Z,.9,.25); s.seq('hat',HO,'..x...x...x...x.',D,Z,.8,.25)
    for i in range(12):
        b=4*i; r=RT[i]; c=CH[i]; up=b>=D
        s.notes('bass',tri,[(q*.5,.42,r+(12 if q%2 else 0)) for q in range(8)] if not up else [(q*.25,.21,r+(12,0,12,12)[q%4]) for q in range(16)],b)
        pat=(0,.75,1.5,2.5,3.25) if i<4 else (0,.5,.75,1.5,2,2.5,2.75,3.5); [s.add('arp',arp(tuple(x+12 for x in c),.16),b+q,1. if q in(0,2) else .8,-.3) for q in pat]
        if not up:
            s.notes('leadA',leadA,HK[i%4],b,1.,.05)
            if i>=4: s.notes('leadB',leadB,[(q+.5 if q+.5<4 else q,.2,n+12) for q,d,n in HK[i%4][:-1]],b,.8,.4)
        else:
            s.notes('leadA',leadA,WIN[i-8],b,1.,-.12); s.notes('leadB',leadB,[(q,d,n-(5 if i in(8,9) else 4)) for q,d,n in WIN[i-8]],b,1.,.3); s.notes('leadB',leadB,[(q*.25,.2,c[q%3]+24) for q in range(16)],b,.45,-.45)
    s.add('fx',rise(4*BT,57,81),D-4,.5); s.add('fx',noise(1.2,16000,.35,7),D,.7); [s.add('fx',leadB(n,.1),D+.08*k,.9,.2) for k,n in enumerate((76,79,84,88,91))]; s.add('fx',noise(.6,16000,.15,7),0,.3)
    return s
LEVEL=dict(kick=-16,snare=-18.5,roll=-25,hat=-30,bass=-17,arp=-24,leadA=-18.5,leadB=-24,fx=-26)
SPACE=dict(leadA=(.07,.14),leadB=(.08,.10),arp=(.05,0),snare=(.06,0),fx=(.10,.08)); LOW=dict(leadA=170,leadB=300,arp=260,hat=3000,snare=130,roll=180,fx=250)
PUMP=(.14,.10); ROOM=(.35,.7); MUSIC=1.3; FX=.9; MOTOR=.30
# ------------------------------------------------------------- the real sounds on top
Z_=np.load(f'{HERE}/data/flights.npz')
def prop(k): A=Z_[k]; return A[:,0]-(0),A[:,14:18]
P5,P10,P12,P13,PB,P30,PV,PW=[BT*q for q in (6,10,15,20,25,30,37,43)]
def tick(m,a,b,hz,g,p=.25):
    """one tick for every look the flight controller takes"""
    x=np.pad(pulse(np.array(2093.),.5,int(.012*SR),4)*env(int(.012*SR),.0005,.006)[:,0],(0,20)); t=a
    while t<b-.015: m.add(x,t,g,p); t+=1/hz
def effects(m):
    ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),150.); g=np.zeros(len(ts)); rate=np.ones(len(ts))
    def seg(a,b,k,f,r=1.,v=1.):
        A=Z_[k]; T=A[:,0]; q=(ts>=a)&(ts<b); u=ts[q]-a; rps[q]=np.stack([np.interp(f(u),T,A[:,14+i]) for i in range(4)],1); g[q]=v*np.clip(u/.03+(a==0),0,1)*np.clip((b-a-u)/.03+(b>=DUR),0,1); rate[q]=r
    o=6*BT
    if OPENING=='A': seg(0,o,'n2b',lambda u:5+14/30+u)
    if OPENING=='E': seg(0,o,'n2b',lambda u:5+u)
    if OPENING=='B': seg(0,o,'b30',lambda u:7.60+u/2.4*.37,.3,.9)
    if OPENING=='C': seg(0,o,'n50',lambda u:5.5+u,1,.9)
    if OPENING=='D': seg(0,o,'n5b',lambda u:5+np.maximum(0,u-.5),1,.8)
    def TS(u): return np.where(u<.8,7.2+u,np.where(u<1.6,8+(u-.8)*.4,8.32+u-1.6))
    seg(P5,P10,'n5',lambda u:5+u); seg(P10,P12,'n10',lambda u:5+u); seg(P12,P13,'n12_18',lambda u:11.2+u); seg(P13,PB,'b13',lambda u:5.2+u); seg(PB,P30,'b13',lambda u:7.2+u); seg(P30,PV,'b30',TS); seg(PV,PW,'b400',lambda u:7.62+u); seg(PW,DUR,'n400',lambda u:5+u)
    m.motors(ts,rps,rate,g)
    def crash(t,k=1.,p=0.): m.hit('drone',t,.8*k,p); m.play('hits/wood_heavy_001',t,.5*k,p,-3); m.play('hits/plate_light_002',t+.03,.3*k,p); m.play('hits/generic_light_003',t+.22,.25*k,-.2)
    def ball(t,k=1.,p=0.): m.play('hits/soft_medium_001',t,.8*k,p,4); m.play('hits/punch_heavy_001',t,.45*k,p,3); m.hit('drone',t,.35*k,p)
    tick(m,P5,P10,5,.20); tick(m,P10,P12,10,.15); tick(m,P12,P13,12,.12); tick(m,P13,P30,13,.09); tick(m,P30,P30+.8,30,.05)
    if OPENING=='A': tick(m,1-14/30,o,2,.3); crash(CR['oA'],.9)
    if OPENING=='E': tick(m,0,o,2,.3); crash(CR['n2b'],.9)
    if OPENING=='B': m.whoosh(1.5,.7,-9,.4,-.1)
    if OPENING=='C': crash(CR['oA'],.6,-.5); crash(CR['n10'],.6,.5)
    if OPENING=='D': crash(.5+CR['n5b'],.9,.3)
    if OPENING=='E': [m.play('hits/metalclick',q*.5,.35,0,-4) for q in range(5)]
    crash(P5+CR['n5']); crash(P10+CR['n10']); m.whoosh(PB+.20,.5,0,.5,-.2); ball(PB+.79); crash(PB+CR['b13']-2.2)
    m.whoosh(P30+.20,.5,0,.5,-.2); ball(P30+.8,1.1); m.whoosh(PV-.1,.4,0,.5,-.2); ball(PV+.37,.7,-.4); ball(PV+.37,.7,.4)
    [m.play('hits/perc_snap2',q,.25,0,5) for q in (P10,P12,P13,PB,P30,PV,PW)]
    for k in range(9): m.play('hits/metalclick',DUR-.78+k*.085,.22,0,6-k)
def floor(k,t0):
    A=Z_[k]; q=np.where((A[:,0]>t0)&(-A[:,3]<.10))[0]; return float(A[q[0],0]-t0) if len(q) else 9.
CR={k:floor(k,5.) for k in ('n2b','n5','n5b','n10','b13')}
CR['oA']=CR['n2b']-14/30                                # the opening starts just before it lets go
