"""The noodle arms short. One song, one tempo (128.57), one drop: the noodle drone hops and flips at 13.07 s. The same song under all five openings.
FEEL: silly, sunny, pleased with itself. STYLE: fifties doo-wop, twelve little beats to the bar.
BAND: finger snaps, upright bass, a bass singer going bom ba bom, "ooh" singers, brushed drums, piano triplets, a little guitar chop, and from the drop a tenor sax.
Bass, piano, singers, guitar, sax and drums are recorded instruments (FluidR3 GM soundfont, MIT), the bass singer's words and the snaps are made here.
10 bars, E flat, one chord a bar. The bom ba bom never changes its rhythm.
python3 kit.py make soft_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)"""
import sys,os,math; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=14/30; DUR=40*BT; DROP=28*BT; BEATS=40; NR=np.random.default_rng(31); OPENING=os.environ.get('OPENING','A')
norm=lambda x:x/max(np.abs(x).max(),1e-9); hz_=lambda n:440*2**((n-69)/12); T3=1/3
_c={}
def memo(f):
    def g(*a): k=(f.__name__,)+tuple(round(x,3) if isinstance(x,float) else x for x in a); _c[k]=_c[k] if k in _c else f(*a); return _c[k]
    return g
# ------------------------------------------------------------- the band
@memo
def upright(n,d):
    """a plucked double bass: a soft string, a woody thump, the finger leaving the string"""
    m=int((d+.25)*SR); t=np.arange(m)/SR; f=hz_(n); x=sum(a*np.sin(2*np.pi*f*k*(1+.0004*k*k)*t+k*.7)*np.exp(-t*(1.9+1.5*k)) for k,a in enumerate((1.,.62,.34,.20,.12,.07,.04),1)); x+=.35*np.sin(2*np.pi*(f*1.0)*t-2.4*np.exp(-t/.02))*np.exp(-t/.07); k=filt(NR.normal(size=m),300,1600)*np.exp(-t/.012); return norm(x+.55*k/np.abs(k).max())*env(m,.003,.20)[:,0]
VOW={'oo':((320,70,1.),(780,100,.22),(2250,160,.025)),'oh':((450,80,1.),(840,100,.45),(2500,170,.05)),'ah':((710,95,1.),(1130,110,.60),(2600,180,.12)),'mm':((250,70,1.),(950,160,.05),(2200,200,.01))}
def sing(n,d,v0,v1,when,vib=.006,rate=5.3,slide=0.,breath=.02,seed=0,a=.03,rel=.08):
    """one singer on one note: a buzz through a throat that moves from one vowel to another"""
    m=int((d+rel)*SR); t=np.arange(m)/SR; r=np.random.default_rng(seed); w=vib*np.sin(2*np.pi*rate*t+r.uniform(0,6))*np.clip((t-.15)/.25,0,1)+.0018*filt(r.normal(size=m),None,6)/.02*0
    f=hz_(n+slide*np.exp(-t/.05))*(1+w)*(1+r.uniform(-.0035,.0035)); p=np.cumsum(f)/SR; K=max(3,int(min(44,7000/hz_(n)))); x=np.zeros(m)
    for k in range(1,K): x+=np.sin(2*np.pi*k*p+k*k*.13)/k**1.15
    x=x+breath*filt(r.normal(size=m),900,5000)*4; A=sum(g*filt(x,c-b,c+b) for c,b,g in VOW[v0]); B=sum(g*filt(x,c-b,c+b) for c,b,g in VOW[v1]); u=1/(1+np.exp(-(t-when)/.018)); return norm(A*(1-u)+B*u)*adsr(m,a,.25,.85,rel,d)
@memo
def bom(n,d,w):
    """the bass singer. w: the word"""
    v={'bom':('oh','mm',d*.55),'ba':('ah','ah',0.),'doo':('oo','oo',0.)}[w]; x=sing(n,d,*v,vib=.003,slide=-1.6,seed=int(n)*7+len(w),a=.008,rel=.05); m=len(x); t=np.arange(m)/SR; return norm(x+.16*np.sin(2*np.pi*hz_(n)*1.0*t)*np.exp(-t/.05)*(w!='doo'))
_v={}
def oohs(ch,d,v='oo'):
    k=(ch,round(d,3),v)
    if k not in _v:
        o=0
        for i,n in enumerate(ch):
            for j in range(3): o=o+pan2(sing(n+NR.uniform(-.06,.06),d,'oo',v,d*.25,vib=.0065,rate=5+.25*j+.1*i,slide=-.5,seed=100*i+j+int(n),a=.05,rel=.12),(-.55,0,.55)[i%3]+(j-1)*.14)
        _v[k]=o/np.abs(o).max()
    return _v[k]
@memo
def high(n,d,sl): return sing(n,d,'oo','ah',d*.35,vib=.010,rate=5.8,slide=sl,breath=.03,seed=int(n)+5,a=.03,rel=.10)
@memo
def piano(n,d):
    """an old upright piano, two strings a hair apart"""
    m=int((d+.25)*SR); t=np.arange(m)/SR; f=hz_(n); x=0
    for c in (-.0016,.0019):
        for k in range(1,10): q=f*(1+c)*k*math.sqrt(1+.00035*k*k); x=x+np.sin(2*np.pi*q*t+k+c*900)*math.exp(-.34*k)*np.exp(-t*(2.2+.9*k))
    h=filt(NR.normal(size=m),700,3200)*np.exp(-t/.006); return norm(x+.16*h/np.abs(h).max())*env(m,.0015,.2)[:,0]
@memo
def snap(j):
    """two or three people snapping their fingers"""
    o=np.zeros((int(.20*SR),2)); t=np.arange(len(o))/SR
    for i in range(3): r=np.random.default_rng(50+j*7+i); q=int(r.uniform(0,.007)*SR); f=r.uniform(1900,2600); x=(np.sin(2*np.pi*f*t)*np.exp(-t/.011)+.7*norm(filt(r.normal(size=len(t)),1500,6500))*np.exp(-t/.007)); o[q:]+=pan2(x[:len(x)-q],(i-1)*.45)
    return o/np.abs(o).max()
@memo
def brush(j,d,g):
    """a brush: a swish across the skin, or a light tap"""
    m=int(d*SR); t=np.arange(m)/SR; r=np.random.default_rng(80+j); x=filt(r.normal(size=m),1800,8500); e=np.sin(np.pi*np.clip(t/d,0,1))**1.3 if g<.5 else np.exp(-t/.045)*np.minimum(1,t/.002); return norm(x*e)
SK=kick(120,52,.13,.25,1.2)
# ------------------------------------------------------------- recorded instruments: every note of one played once by fluidsynth, then cut up
import subprocess,struct,tempfile
SF=os.environ.get('SF2','/usr/share/sounds/sf2/FluidR3_GM.sf2'); _g={}
def vl(n):
    o=[n&127]; n>>=7
    while n: o.insert(0,128|n&127); n>>=7
    return bytes(o)
def gm(prog,notes,hold,vel,drums=False):
    """{note: stereo sound}. 480 ticks = half a second"""
    k=(prog,tuple(notes),hold,vel,drums)
    if k in _g: return _g[k]
    c=9 if drums else 0; gap=hold+1.; tk=lambda q:int(q*960); e=bytes([0,0xC0|c,prog,0,0xB0|c,91,0,0,0xB0|c,93,0])
    for i,n in enumerate(notes): e+=vl(tk(.0) if i==0 else tk(gap-hold))+bytes([0x90|c,n,vel])+vl(tk(hold))+bytes([0x80|c,n,0])
    e+=vl(tk(1.))+b'\xff\x2f\0'; d=tempfile.mkdtemp(); f=d+'/a.mid'; open(f,'wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(e))+e)
    subprocess.run(['fluidsynth','-ni','-q','-R','0','-C','0','-g','.6','-r',str(SR),'-F',d+'/a.raw','-T','raw','-O','float',SF,f],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); x=np.fromfile(d+'/a.raw',np.float32).reshape(-1,2).astype(float); L=int(gap*SR); _g[k]={n:x[i*L:(i+1)*L]/max(np.abs(x[i*L:(i+1)*L]).max(),1e-6) for i,n in enumerate(notes)}; return _g[k]
def cut(x,d,rel=.06,a=.0):
    m=min(len(x),int((d+rel)*SR)); o=x[:m].copy(); r=min(m,int(rel*SR)); o[-r:]*=np.linspace(1,0,r)[:,None]**1.5
    if a: q=int(a*SR); o[:q]*=np.linspace(0,1,q)[:,None]
    return o
RG=range
AB=lambda n,d:cut(gm(32,RG(26,56),1.2,105)[n],d,.07); PN=lambda n,d,v=80:cut(gm(0,RG(53,80),.8,v)[n],d,.10); OO=lambda n,d:cut(gm(53,RG(42,84),2.2,88)[n],d,.16,.02); AA=lambda n,d:cut(gm(52,RG(42,84),2.2,88)[n],d,.16,.02); SX=lambda n,d:cut(gm(66,RG(53,82),1.4,108)[n],d,.07,.008); GT=lambda n,d:cut(gm(26,RG(53,80),.5,95)[n],d,.05); DK=lambda n:cut(gm(40,(36,38,39,40,42,44,46,51,59),.6,105,True)[n],.5,.2)
def chord(f,ch,d,*a,wide=.5): o=sum(f(n,d,*a)*np.array([1-wide*(i-1)/2*(1 if i!=1 else 0),1+wide*(i-1)/2*(1 if i!=1 else 0)]) for i,n in enumerate(ch)); return o/np.abs(o).max()
# ------------------------------------------------------------- the song. bars: root of the bass, the ooh chord, the root the bass singer uses
Eb,C_,Ab,Bb=39,36,32,34
CH={'I':(Eb,(58,63,67),51),'vi':(C_,(60,63,67),48),'IV':(Ab,(60,63,68),44),'V':(Bb,(58,62,68),46)}; SEQ=['I','vi','IV','V','I','vi','V','I','vi','V']      # bar 7 is the drop, bar 9 leads home
BOM=[(0,.55,'bom',0),(1.,.28,'ba',0),(1+2*T3,.28,'ba',0),(2.,.55,'bom',7),(3.,.28,'doo',7),(3+2*T3,.28,'ba',4)]                       # the bass singer, every bar
HIGH={7:[(0,1.9,75,-3.),(2+2*T3,1.2,74,-.6)],8:[(0,1.9,72,-1.),(2+2*T3,1.2,75,-1.)],9:[(0,1.6,77,-2.),(2,.9,74,-.5),(3,.9,70,-.5)]}
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,40; add0=s.add; J=np.random.default_rng(5); late=dict(snap=.012,kit=.004,piano=.006,ooh=.015,wop=.01,sax=.020,guit=.010,bom=.012)      # people, not a clock: everyone a few ms off, the sax leans back
    def add(k,x,b,g=1.,p=0.,**w): add0(k,x,b if b<=0 or k in('kick','crash') else b+(late.get(k,0)+J.normal(0,.005))/BT,g*(1 if k=='crash' else J.uniform(.86,1.08)),p,**w)
    s.add=add; assert (D,s.first)==(28,0),(D,s.first)
    HC=load('drums/drum_cymbal_closed').mean(1); HC=HC[:int(.20*SR)]*env(int(.20*SR),.002,.12)[:,0]
    for b in range(Z):
        if b%2: s.add('snap',snap(b//2%4),b,1.); s.add('kit',DK(38 if b<D else 40),b,(.55,.9)[b>=D],-.08)
        if b>=D: s.add('kit',DK(51),b,.5,.25); s.add('kit',DK(51),b+2*T3,.32,.25)
        s.add('brush',brush(b%4,.40,.3),b+.02,.55,.25); s.add('brush',brush(4+b%3,.16,.8),b,(.45,1.)[b%2],-.1); s.add('brush',brush(8+b%3,.12,.8),b+2*T3,.5,.1)
        if b%2==0 or b>=D: s.add('kick',SK,b,1. if b%2==0 else .7); s.kicks.append((s.T(b),.7))
        if b>=D: s.add('ride',HC,b,.9,.3); s.add('ride',HC,b+2*T3,.6,.3)
    for i,q in enumerate(SEQ):
        r,ch,v=CH[q]; b=4*i; up=b>=D; nr=CH[SEQ[(i+1)%10]][0]; fif=r+7
        for t,n,g in ((0,r,1.),(1,fif if fif<46 else fif-12,.85),(2,r+(12 if r<37 else 0),.95),(3,r+4 if q!='vi' else r+3,.85),(3+2*T3,nr+(1 if nr<r else -1),.65)): s.add('bass',AB(n,BT*(.95 if t==int(t) else .33)),b+t,g)
        for t,d,w,o in BOM: n=v+o-(12 if v+o>56 else 0); n=n if w!='ba' or o!=4 or q!='vi' else v+3; s.add('bom',bom(n,d*BT,w),b+t,(1. if w=='bom' else .85),.05)
        s.add('ooh',chord(OO,ch,2.9*BT)+.35*chord(AA,ch,2.9*BT)*up,b,.8 if i<2 else .95); [s.add('wop',chord(AA,ch,d*BT),b+t,g) for t,d,g in ((3,.30,.8),(3+2*T3,.24,1.))]; s.add('oohb',oohs(ch,2.9*BT,'oo' if not up else 'ah'),b,.9)
        for k in range(12): s.add('piano',chord(PN,ch,.85*T3*BT,(64,96)[up]),b+k*T3,(1.,.66,.74)[k%3]*(.62,1.)[up],-.1)
        for k in (1,3): s.add('guit',chord(GT,tuple(n+(12 if n<60 else 0) for n in ch),.16),b+k,.9,.35)
        if up:
            for t,d,n,sl in HIGH[i]: s.add('sax',SX(n-12,d*BT),b+t,1.,.05)
    # the one build: two bars, the singers climb and swell, the brushes double up, a slide up into the drop
    for j,ch in enumerate(((60,63,67),(62,65,70),)): q=chord(AA,ch,3.95*BT); s.add('swell',q*np.linspace(.15+.35*j,.5+.5*j,len(q))[:,None],D-8+4*j,1.)
    for k in range(12): s.add('roll',brush(4+k%3,.10,.8),D-4+k*T3,.35+.05*k,.0)
    for t,n in ((D-2,58),(D-1,62),(D-T3*2,63),(D-T3,65)): s.add('sax',SX(n,.9*(1. if t<D-1 else T3)*BT),t,.8)
    s.add('crash',crash(.9),D,.6); s.add('crash',crash(.5),0,.16); return s
LEVEL=dict(snap=-22.5,brush=-29,kick=-31,kit=-26.5,ride=-34,bass=-18.5,bom=-17.5,ooh=-19,oohb=-30,piano=-22.5,guit=-30,wop=-21,sax=-18.5,swell=-24,roll=-31,crash=-30)
SPACE=dict(snap=(.30,.10),bom=(.12,0),ooh=(.28,0),wop=(.25,0),oohb=(.35,0),piano=(.18,0),guit=(.25,0),sax=(.25,.08),swell=(.35,0),brush=(.08,0),kit=(.12,0),crash=(.15,0)); LOW=dict(snap=500,brush=900,kit=140,ride=2500,ooh=160,wop=200,oohb=300,piano=140,guit=250,sax=150,swell=220,roll=900,crash=400,bom=75)
PUMP=(.0,.12); ROOM=(.7,.6); MUSIC=1.4; FX=.80; MOTOR=.16
# ------------------------------------------------------------- the real sounds on top
LOG={k:np.load(f'{HERE}/data/{k}.npz')['P'] for k in ('t0','t33','t67','t100')}
R0,R33,R67,FO,WH,DR,LP=[BT*q for q in (4,8,14,20,24,28,37)]
slow=lambda a:(lambda u:a+np.minimum(u,3*BT)+.25*np.maximum(0,u-3*BT))
def squeak(m,t,g=.3,pitch=0,p=0.):
    """foam rubbing on foam"""
    n=int(.20*SR); q=np.arange(n)/SR; f=(520+160*np.sin(np.pi*q/.20)+30*np.sin(2*np.pi*31*q))*2**(pitch/12); x=np.sin(2*np.pi*np.cumsum(f)/SR+1.6*np.sin(2*np.pi*np.cumsum(f*.5)/SR)); x=x*(.6+.4*np.sign(np.sin(2*np.pi*47*q)))*np.sin(np.pi*q/.20)**.7; m.add(filt(x,350,5000),t,g,p)
def boing(m,t,g=.4,f0=150,p=0.,d=.45):
    """a noodle let go: a low wobble that settles"""
    n=int(d*SR); q=np.arange(n)/SR; f=f0*(1+.35*np.exp(-q/.10)*np.cos(2*np.pi*9*q)); x=np.sin(2*np.pi*np.cumsum(f)/SR)+.3*np.sin(4*np.pi*np.cumsum(f)/SR); m.add(x*np.exp(-q/.13)*np.minimum(1,q/.004),t,g,p)
def puff(m,t,g=.5,d=.24):
    """blowing air into something"""
    n=int(d*SR); q=np.arange(n)/SR; x=filt(NR.normal(size=n),500,3800)*np.sin(np.pi*np.clip(q/d,0,1))**.8; m.add(norm(x),t,g,.3)
def effects(m):
    ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),0.1); g=np.zeros(len(ts)); rate=np.ones(len(ts))
    def seg(a,b,k,f,r,v):
        P=LOG[k]; q=(ts>=a)&(ts<b); u=ts[q]-a; rps[q]=np.stack([np.interp(f(u),P[:,0],P[:,8+i]) for i in range(4)],1); g[q]=v*np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); rate[q]=r
    if OPENING=='A': seg(0,R0,'t0',lambda u:.42+u,1,1.)
    if OPENING=='B': seg(0,R0,'t100',lambda u:4.5+u,1,1.1)
    if OPENING=='D': seg(0,R0,'t33',lambda u:.95+.85*u,1,1.1)
    seg(R0,R33,'t0',lambda u:2.15+u,1,.8); seg(R33,R67,'t33',slow(1.45),1,.9); seg(R67,FO,'t67',slow(2.95),1,1.); seg(FO,WH,'t100',lambda u:.8+1.05*u,1,1.2); seg(WH,DR,'t100',lambda u:2.32+.34*u,.6,1.); seg(DR,LP-.18,'t100',lambda u:3.03+u,1,1.15); m.motors(ts,rps,rate,g)
    if OPENING=='A': m.whoosh(.35,.5,-4,-.2,.2)
    if OPENING=='B': m.whoosh(.55,.45,-5,-.3,.5); boing(m,.15,.25,170); boing(m,1.25,.3,130,.2)
    if OPENING=='C': [squeak(m,.25+.93*i,.16,(0,3)[i]) for i in (0,1)]; boing(m,.75,.25,140,.2); m.play('hits/cloth2',.1,.25,-.2)
    if OPENING=='D': m.whoosh(.4,.6,-4,-.4,.4); boing(m,.95,.25,150,.3)
    if OPENING=='E': boing(m,.02,.35,160,-.2,.7); boing(m,.93,.35,160,-.2,.7); m.play('hits/cloth3',.05,.2)
    for a in (R0,R33,R67,FO): m.whoosh(a-.04,.22,3,-.4,.3); m.play('hits/card_slide_2',a,.35,-.3,2)          # the number changes
    squeak(m,R33+.35,.12,0,-.2); boing(m,R33+.75,.22,170,.2)
    for j in range(3): boing(m,R67+.15+.44*j,.20,(150,165,140)[j],(-.3,.3,0)[j],.3)
    squeak(m,FO+.35,.16,-3,-.3); squeak(m,FO+.62,.16,-1,.3); m.play('hits/cloth4',FO+.9,.35); m.play('hits/perc_snap2',WH+.10,.35,-.3,1); m.play('hits/perc_snap2',WH+.30,.35,.3,3)
    boing(m,DR+.03,.5,120,0,.6); m.whoosh(DR+.05,.45,-3,-.4,.4); m.whoosh(DR+1.9,.6,-4,.4,-.1); m.whoosh(DR+3.15,.55,-5,.3,-.3)
    h=DR+3.93; m.play('hits/soft_heavy_001',h,.9,-.1,-3); m.play('hits/punch_heavy_001',h,.35,-.1,-3); m.play('hits/plank_medium_001',h+.02,.35,-.1,4); boing(m,h+.05,.4,110,-.2,.6); m.play('hits/generic_light_001',h+.16,.3,.1,2)
    for j in range(3): puff(m,LP+.308*j+.02,.30,.24); squeak(m,LP+.308*j+.16,.10,2+3*j,.2)
    m.play('hits/perc_snap2',LP+.93,.5,.1,0)
