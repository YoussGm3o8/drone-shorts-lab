"""The song for the drone against the train. STYLE: flat out bluegrass. A runaway train wants a train beat: brushes on every sixteenth, slapped upright bass, a rolling banjo, and a fiddle that takes over when the drone gets away.
151 bpm, 48 beats, one drop on beat 39 (the 65 degree drone clears the train).      python3 kit.py make lean_song.py out [video.mp4]"""
import sys,os,json; sys.path.insert(0,os.environ.get('SOUND_KIT',os.path.join(os.path.dirname(os.path.abspath(__file__)),'sound')))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); VER=os.environ.get('V','A')
DUR=572/30; DROP=461/30; BEATS=48
RN=np.random.default_rng(11)
ev=lambda *a:np.asarray(env(*a)).reshape(-1)
def string(n,d,dec=.5,bright=.5,pick=.13,soft=0.,ring=.05):
    """a plucked string: noise going round a loop, losing its top a little every time"""
    f=hz(n); N=SR/f; s=1-bright; q=N-1+s/2; D=int(q); fr=q-D; g=10**(-3/(f*dec*3.2)); L=int((min(d,3.)+ring)*SR)
    x=np.zeros(L); m=int(N)+1; e=RN.uniform(-1,1,m); 
    if soft: e=lfilter([1-soft],[1,-soft],e); e/=np.abs(e).max()
    x[:m]=e[:L]; k=max(1,int(pick*N)); y=x.copy(); y[k:]-=x[:-k]*.9
    lo=np.array([s/2+.0,1-s/2]); fx=np.array([1-fr,fr]); h=np.convolve(lo,fx)*g; a=np.zeros(D+len(h)); a[0]=1; a[D:D+len(h)]-=h
    o=lfilter([1.],a,y); return o/(np.abs(o).max()+1e-9)*ev(L,.0005,ring)
def banjo(n,d):
    x=string(n,max(d,.35),.42,.62,.10); b=filt(x,350,1100)*1.1+filt(x,1500,5200)*.9+x*.35            # the skin head rings in the middle, the pick clicks on top
    t=np.arange(len(x))/SR; k=filt(RN.normal(size=len(x)),900,3500)*np.exp(-t/.004)*.35; return np.tanh(1.3*(b+k))*np.exp(-t/.55)
def strum(ch,d,up=False):
    o=np.zeros(int((d+.12)*SR)); c=sorted(ch,reverse=up)
    for i,n in enumerate(c): x=string(n,d,.5,.55,.2,.3); j=int(i*.007*SR); o[j:j+len(x)]+=x[:len(o)-j]*.6
    return filt(o,180,7000)
def bassv(n,d):
    x=shift(load('guitar/bass_woodsy_c'),n-36).mean(1)[:int((d+.05)*SR)]; x=x*ev(len(x),.001,.05); t=np.arange(len(x))/SR
    return np.tanh(2.*x/np.abs(x).max())+filt(RN.normal(size=len(x)),700,2600)*np.exp(-t/.012)*.16          # the slap of the string on the wood
def brush(a=1.):
    n=int(.11*SR); t=np.arange(n)/SR; return filt(RN.normal(size=(n,2)),1100,9500)*(np.minimum(1,t/.004)*np.exp(-t/(.028+.022*a)))[:,None]*.5
def fiddle(n,d,v=1.):
    D=orch()['vln']; k=min(D,key=lambda q:abs(q-n)); x=shift(load(D[k][sorted(D[k])[-1]][0]),n-k); x=x[int(.05*SR):][:int((d+.06)*SR)]; x=x/np.abs(x).max(); return filt(np.tanh(1.8*x),250,8500)*ev(len(x),.012,.06)[:,None]
_2=lambda f:(lambda *a,**k:(lambda x:np.stack([x,x],1) if x.ndim==1 else x)(f(*a,**k)))
banjo,strum,bassv,str2=_2(banjo),_2(strum),_2(bassv),_2(string)
# key of B, because a real train horn is a B chord. one chord a bar: bass note, chord, banjo strings (low to high, last is the short drone string)
B=(35,(59,63,66,71),(54,59,63,66,71)); E_=(28,(59,64,68,71),(56,59,64,68,71)); Fs=(30,(58,61,66,70),(54,58,61,66,71)); Gm=(32,(56,59,63,68),(56,59,63,68,71))
CH=[B,B,E_,B,Fs,B,Gm,E_,B,Fs,B,E_,B]          # bars start at beat -1, 3, 7 ... 39 is the drop. the last beat is a bar that carries on in the first frame
ROLL=[2,1,4,3,1,4,2,3,2,1,4,3,1,4,3,2]         # which string, sixteen a bar. the same all the way
def song():
    s=track(DUR,BEATS,DROP); A,D,Z=s.first,s.drop,s.beats; assert (A,D)==(-1,39)
    K=kick(120,46,.16,.6,1.4); ST=load('drums/drum_heavy_kick'); SN=filt(load('drums/drum_snare_soft'),180); SH=filt(load('drums/drum_snare_hard'),160); TB=lambda:hat(.045,6500)
    s.seq('kick',K,'x...x...x...x...',A,Z,1.,duck=True); s.seq('brush',lambda:brush(1.),'o.x.o.x.o.x.o.x.',A,Z,1.,.05); s.seq('brush',lambda:brush(.4),'.o.o.o.o.o.o.o.o',A,Z,.9,-.1)
    s.seq('snare',SN,'..x...x...x...x.',A,D,.9); s.seq('snare',SH,'..x...x...x..ox.',D,Z,.9)
    s.seq('stomp',ST,'x.......x.......',11,Z,.9); s.seq('tamb',TB,'..x...x...x...x.',19,Z,.9,.35); s.seq('claps',clap,'....x.......x...',D,Z,1.,-.1)
    for i,(r,ch,st) in enumerate(CH):
        b=4*i+A; up=b>=D; w=min(4,Z-b); fi=r+7 if r<33 else r-5
        s.notes('bass',bassv,[q for q in [(0,.9,r,1.),(1,.9,fi,.85),(2,.9,r,.95),(3,.45,fi,.85),(3.5,.45,CH[(i+1)%len(CH)][0]+(2 if i%2 else -1),.7)] if q[0]<w],b)
        for q in range(int(4*w)):
            k=ROLL[q%16]; s.notes('banjo',banjo,[(q/4,.3,st[k],1. if q%4==0 else .85 if k==4 else .7)],b,1.,-.2)
            if up: s.notes('banjo_up',banjo,[(q/4,.3,st[[2,3,4,3][q%4]]+12,1. if q%4==0 else .7)],b,1.,.3)
        for q in range(int(w)): s.add('chop',strum(ch,.10),b+q+.5,.9 if q%2 else .8,.35)
        if up: s.notes('chords',lambda n,d:str2(n,d,1.6,.5,.2,.3),[(0,min(1.9,w),list(ch),.9),(2,1.9,list(ch),.8)][:2 if w>2 else 1],b,1.,.2)
    # the tune: three notes going up. hummed low from bar 5, the fiddle shouts it when the drone is free
    lo=[(19,1.4,66),(20.5,.9,63),(21.5,1.4,66),(23,1.4,68),(24.5,.9,63),(25.5,1.4,68),(27,1.4,71),(28.5,.9,68),(29.5,1.4,71),(31,1.4,71),(32.5,.9,66),(33.5,1.4,71),(35,1.9,73),(37,1.9,73)]
    hi=[(39,1.4,78),(40.5,.9,75),(41.5,.45,78),(42,.95,80),(43,1.4,83),(44.5,.9,80),(45.5,1.4,76),(47,1.4,78)]
    s.notes('hum',fiddle,lo,0,1.,-.25); s.notes('fiddle',fiddle,hi,0,1.,-.1); s.notes('fiddle',fiddle,[(b,d,{78:75,75:71,80:76,83:80,76:71}[n]) for b,d,n in hi],0,.55,.25)
    # one build, one drop
    s.add('fx',riser(4*s.b,500,8000),D-4,.4); s.seq('roll',SN,'oooo',D-4,D-2,.6); s.seq('roll',SN,'xoxo',D-2,D-1,.8); s.seq('roll',SH,'xxxx',D-1,D,.7)
    s.add('fx',crash(1.3),D,.5); s.add('fx',crash(.8),A,.2)
    for k in s.bus:
        if k not in('fx','roll'): s.bus[k]=s.bus[k]*s.curve([(-1,.72),(31,.70),(38.9,.82),(39,1.12),(46.5,1.05),(48,.74)])[:,None]
    return s
LEVEL=dict(kick=-19,snare=-20,brush=-21,stomp=-20,tamb=-30,claps=-24,bass=-17,banjo=-17.5,banjo_up=-22,chop=-22.5,chords=-23,hum=-26,fiddle=-19,roll=-26,fx=-29)
SPACE=dict(banjo=(.09,0),banjo_up=(.12,0),chop=(.08,0),chords=(.12,0),snare=(.1,0),brush=(.05,0),claps=(.12,0),hum=(.3,0),fiddle=(.2,.05),roll=(.12,0),fx=(.2,0)); LOW=dict(banjo=200,banjo_up=400,chop=220,chords=180,hum=250,fiddle=280,brush=900,tamb=4000,claps=400,snare=150,roll=150,fx=300)
PUMP=(.12,.10); ROOM=(.7,.75); MUSIC=1.4; FX=.9; MOTOR=.24
# ---- the real sounds: motors out of the flight log, the train by its real distance
def flights():
    d=os.path.join(HERE,'data'); return {k:json.load(open(f'{d}/lean_{k}.json')) for k in (10,45,65,90)}
OPEN=dict(A=[(1.5,10,1.72,.52),(1.5,10,2.55,.40)],B=[(1.5,10,1.70,.50),(1.5,10,2.52,.40)],C=[(1.5,10,2.50,.20),(1.5,10,2.80,.10)],D=[(1.5,45,3.604,.07),(1.5,10,2.45,.44)],E=[(1.5,10,2.93,.31),(1.5,10,2.45,.44)])      # length, which flight, where in it, how slowed down
BODY=[(68/30,10,2.47,.49),(72/30,45,2.55,.485),(45/30,90,2.52,.40),(60/30,90,3.10,.36),(48/30,65,2.50,.42),(78/30,65,3.172,.44),(51/30,65,4.316,.55),(60/30,65,5.0,.70)]
def horn(m,t,d,g=.5,bend=0.,p=0.,far=0.):
    """a five note train horn, a B chord: reeds in air horns, a little out of tune"""
    n=int((d+.35)*SR); u=np.arange(n)/SR; a=np.minimum(1,u/.05)*np.interp(u,[0,d,d+.3],[1,1,0]); x=np.zeros(n)
    for i,q in enumerate((59,63,66,68,71)): f=hz(q)*(1+[.002,-.003,.001,.004,-.002][i])*2**(np.interp(u,[0,.08,d*.5,d],[-.5,0,0,bend])/12); ph=np.cumsum(f)/SR; x+=sum(np.sin(2*np.pi*k*ph+i)/k**.8 for k in range(1,9))
    x=filt(np.tanh(.5*x)+.05*RN.normal(size=n),220,3600 if not far else 1500)*a; m.add(np.stack([x,x],1)/np.abs(x).max(),t,g,p,'fx',.5+far)
def effects(m):
    F=flights(); S=OPEN[VER]+BODY; ts=np.arange(0,DUR,.01); rps=np.full((len(ts),4),90.); rate=np.ones(len(ts)); g=np.zeros(len(ts)); near=np.zeros(len(ts)); T0=0.; hits=[]
    for d,k,a,r in S:
        q=(ts>=T0-1e-9)&(ts<T0+d); T=a+r*(ts[q]-T0); c=F[k]; tt=c['t0']+np.arange(len(c['ch']['gap']))*c['dt']; h=c['ev'].get('hit'); on=(T<h) if h else np.ones(len(T),bool)
        y=[np.interp(T,tt[:len(v)],v) for v in (np.array(w) for w in rotors(c))]; rps[q]=np.stack(y,1); rate[q]=r; e=np.clip(np.minimum(ts[q]-T0,T0+d-ts[q])/.03,.0,1); e=np.maximum(e,.5); g[q]=.75*on*e
        near[q]=1/(1+np.abs(np.interp(T,tt,c['ch']['gap']))/5.); 
        if h and a<h<a+r*d: hits.append((T0+(h-a)/r,k))
        T0+=d
    m.motors(ts,rps,rate,g)
    t=np.arange(m.n)/SR; r=np.random.default_rng(6); w=np.interp(t,ts,near); w=np.convolve(w[::480],np.ones(9)/9,'same').repeat(480)[:m.n]; w=np.pad(w,(0,m.n-len(w)),mode='edge')
    x=filt(r.normal(size=(m.n,2)),40,220); x/=x.std(); hiss=filt(r.normal(size=(m.n,2)),700,3200); hiss/=hiss.std(); m.b['amb'][:m.n]+=(x*.42+hiss*.07)*(w**1.4)[:,None]      # the train's rumble grows with its real distance
    b=DUR/BEATS
    for h,k in hits:
        m.whoosh(h-.06,.6,-5); m.hit('drone',h,1.,0,-2); m.play('hits/punch_heavy_001',h,.75,0,-5); m.rain('drone',h+.08,.7,10,.22); 
        horn(m,max(0,h-.95),.80,.16,-.4,.1)
    if VER!='D': horn(m,.0,.75,.16,0.,-.15,.4)
    horn(m,DROP-1.15,1.0,.19,-.6,-.2); m.whoosh(DROP+.02,.6,-6); m.whoosh(3+4.667+.45,.3,2)
def rotors(c): return np.array(c['rps']).reshape(-1,4).T
