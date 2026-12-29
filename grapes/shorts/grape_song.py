"""grapes.mp4. One song, one tempo (107.87), one drop: the moment 56 grapes come back down.
FEEL: cheeky and sunny, "one more, one more". STYLE: cumbia pop with a dembow beat, the vineyard party kind.
BAND (bass, tom, cowbell and brushed snare are recordings): nylon guitar on the off beats, marimba riff, plucked upright bass, accordion, congas and guiro-style shaker over a soft kick.
C Am Dm G, so the G under the build falls into C on the drop. The clip is exactly 12 bars, the end runs into frame 0.
python3 kit.py make grape_song.py out video.mp4"""
import sys,os; sys.path.insert(0,os.environ.get('SOUND_KIT','sound'))
from dronesound import *; from synth import *; from kit import track
from scipy.signal import lfilter
HERE=os.path.dirname(os.path.abspath(__file__)); DUR=26.70; DROP=22.27; BEATS=48; NR=np.random.default_rng(5)
# ------------------------------------------------------------- the band, made here
def string(n,d,bright=.55,ring=.9965,pick=.18,rel=.05,body=((105,.5),(210,.45),(400,.25))):
    """a plucked string: a short burst running round a delay line as long as the note"""
    f=440*2**((n-69)/12); N=int((d+rel*2)*SR); D=SR/f-.5; k=int(D); fr=D-k; L=int(SR/f); e=np.zeros(N); b=NR.uniform(-1,1,L); b=lfilter([bright],[1,bright-1],b); q=max(1,int(pick*L)); b=b-np.roll(b,q); e[:L]=b/np.abs(b).max()
    a=np.zeros(k+3); a[0]=1; g=ring**(220/f*1.0); a[k:k+3]-=g*np.convolve([.5,.5],[1-fr,fr]); x=lfilter([1.],a,e)
    y=x.copy()
    for fc,w in body: y+=w*filt(x,fc*.8,fc*1.25)
    return y*adsr(N,.001,9.,1.,rel,d)*.5
_c={}
def nylon(n,d): 
    k=(n,round(d,2)); 
    if k not in _c: _c[k]=string(n,d,.42,.9950,.22)
    return _c[k]
def upright(n,d):
    """a recorded bass string (low C), softened, with a little warmth under it"""
    x=shift(load('guitar/bass_hard_c'),n-36+.09).mean(1); m=min(len(x),int((d+.08)*SR)); x=filt(x[:m],None,1500); t=np.arange(m)/SR; f=440*2**((n-69)/12); return (.9*x/np.abs(x).max()+.45*np.sin(2*np.pi*f*t)*np.exp(-t/.5)*np.minimum(1,t/.006))*env(m,.002,.06)[:,0]
def marimba(n,d):
    f=440*2**((n-69)/12); N=int(1.1*SR); t=np.arange(N)/SR; T=.42*(440/f)**.6; x=np.sin(2*np.pi*f*t)*np.exp(-t/T)+.30*np.sin(2*np.pi*3.93*f*t)*np.exp(-t/(T*.22))+.10*np.sin(2*np.pi*9.3*f*t)*np.exp(-t/(T*.09)); x+=filt(NR.normal(size=N),500,3000)*np.exp(-t/.004)*.18; return x*env(N,.0008,.1)[:,0]*.6
def accordion(n,d,fc=3800):
    f=440*2**((n-69)/12); N=int((d+.12)*SR); t=np.arange(N)/SR; o=np.zeros((N,2))
    for c,p,g in ((-7,-.5,1.),(0,.0,1.1),(8,.5,1.),(1200,.2,.35)):
        q=saw(np.full(N,f*2**(c/1200)),NR.random()); q=q-.45*np.roll(q,int(SR/f*.5)); o+=pan2(q,p)*g
    o=filt(o,220,fc)+.25*filt(o,900,1700); return o*(adsr(N,.018,.4,.82,.06,d)*(1+.05*np.sin(2*np.pi*5.2*t)))[:,None]*.28
def conga(f=210,slap=0.,dec=.16):
    N=int(.45*SR); t=np.arange(N)/SR; x=np.sin(2*np.pi*np.cumsum(f*(1+.35*np.exp(-t/.012)))/SR)*np.exp(-t/dec)+.3*np.sin(2*np.pi*f*1.58*t)*np.exp(-t/(dec*.4)); x+=filt(NR.normal(size=N),900,5000)*np.exp(-t/(.006+.02*slap))*(.25+.6*slap); return np.tanh(1.2*x)*env(N,.0005,.05)[:,0]
def shaker(l=.05,at=.012):
    N=int((l*4+at)*SR); t=np.arange(N)/SR; x=filt(NR.normal(size=N),4200,13000); return x/x.std()*.25*np.where(t<at,(t/at)**1.5,np.exp(-(t-at)/l))*env(N,.001,.01)[:,0]
def rim(): N=int(.12*SR); t=np.arange(N)/SR; return np.tanh(2*(np.sin(2*np.pi*1720*t)*np.exp(-t/.010)+.7*np.sin(2*np.pi*480*t)*np.exp(-t/.022)))*env(N,.0004,.02)[:,0]*.7
def plop(n,g=1.):
    """a grape going in: a drop of water with a clear note, sitting in the song's key"""
    f=440*2**((n-69)/12); N=int(.32*SR); t=np.arange(N)/SR; p=np.cumsum(f*(1-.45*np.exp(-t/.011)))/SR; x=np.sin(2*np.pi*p)*np.exp(-t/.085)+.25*np.sin(4*np.pi*p)*np.exp(-t/.03); x+=filt(NR.normal(size=N),700,2600)*np.exp(-t/.005)*.25; return x*env(N,.0015,.05)[:,0]*g
# ------------------------------------------------------------- the song
CH=[('C',36,(55,60,64,67)),('Am',33,(57,60,64,69)),('Dm',38,(57,62,65,69)),('G',31,(55,59,62,67))]
RIFF=[[76,79,76,74,72,67],[76,81,76,74,72,69],[77,81,77,76,74,69],[74,79,74,72,71,67]]; RT=[(0,.6),(.75,.6),(1.5,.45),(2,.45),(2.5,.8),(3.5,.45)]
def song():
    s=track(DUR,BEATS,DROP); D,F0=s.drop,0; Z=F0+48                 # bars start at 0, 4, ... D=40. frame 0 is the first beat, what rings past the end comes back at the start
    K=kick(130,50,.15,.12,1.1); r_=shift(load('drums/drum_bass_soft'),-1).mean(1); K[:len(r_)]+=.7*r_[:len(K)]/np.abs(r_).max(); SN=load('drums/drum_snare_soft').mean(1); SN=filt(SN/np.abs(SN).max(),None,7000); TM=lambda st:shift(load('drums/drum_tom_hi_soft'),st).mean(1); BELL=filt(shift(load('drums/drum_cowbell'),-2).mean(1),None,6000); mixin=lambda x,y,w:(lambda o:(o.__setitem__(slice(0,min(len(o),len(y))),o[:min(len(o),len(y))]+w*y[:min(len(o),len(y))]/np.abs(y).max()),o)[1])(x.copy()); C1,C2,C3=mixin(conga(215),TM(5),.7),mixin(conga(165,0,.2),TM(1),.7),conga(330,1.,.07); R_=rim(); CL=clap()
    # the beat: soft four to the floor, dembow on the rim and congas, shaker running. frame 0 to the end
    s.seq('kick',K,'x...x...x...x...',F0,D,.95,duck=True); s.seq('kick',K,'X...x...X...x.o.',D,Z,1.05,duck=True)
    s.seq('rim',R_,'...x..x....x..x.',F0,Z,.8,.18); s.seq('snare',SN,'...x..x....x..x.',12,D,.5,-.05); s.seq('snare',SN,'...X..X....X..X.',D,Z,.8,-.05)
    s.seq('shaker',lambda:shaker(),'x.oxx.oxx.oxx.ox',F0,Z,.8,-.35); s.seq('shaker',lambda:shaker(.022,.006),'.o.o.o.o.o.o.o.o',20,Z,.6,.4)
    s.seq('bell',BELL,'x...x...x...x.x.',D,Z,.8,.3); s.seq('bell',BELL,'x.......x.......',24,D,.45,.3)
    s.seq('conga',C1,'......x.......xx',F0,Z,.8,.35); s.seq('conga',C2,'...o.......x....',F0,Z,.7,.45); s.seq('conga',C3,'..o..o..x.o..o..',4,Z,.5,.25)
    s.seq('clap',CL,'....x.......x...',28,D,.35); s.seq('clap',CL,'....x.......x...',D,Z,.8)
    for i,b in enumerate(range(F0,Z,4)):
        nm,r,ch=CH[(i+2)%4]; up=b>=D; r2=r+7 if r+7<44 else r-5
        s.notes('bass',upright,[(0,1.3,r,1.),(1.5,.45,r+12 if up else r,.7),(2,.9,r2,.9),(3,.45,r,.8),(3.5,.45,r2,.75)],b)
        for q,v in ((.5,.8),(1.5,1.),(2.5,.8),(3.5,1.)):                               # guitar: short strums off the beat
            for j,n in enumerate(ch): s.add('guitar',nylon(n,.26),b+q+j*.018,v*(.9 if j else 1.),-.4)
        for q,j in ((0,0),(.75,2),(2,1),(2.75,3)): s.add('guitar',nylon(ch[j],.5),b+q,.55,-.4)
        L=[(t,d,n,.95 if k in(0,2) else .8) for k,((t,d),n) in enumerate(zip(RT,RIFF[(i+2)%4]))]
        s.notes('riff',marimba,L,b,1.,.22)
        if b>=8: s.notes('riff_low',marimba,[(t,d,n-12,v) for t,d,n,v in L],b,.8,.1)
        if up:                                                                          # the drop: the accordion takes the riff with the marimba, a third below too
            s.notes('acc',accordion,[(t,d,n,v) for t,d,n,v in L],b,1.,-.12); third=lambda n:max([m for m in range(n-5,n-2) if m%12 in(0,2,4,5,7,9,11)] or [n-3]); s.notes('acc',accordion,[(t,d,third(n),v*.6) for t,d,n,v in L],b,1.,.25)
        if 16<=b: s.notes('acc_pad',lambda n,d:accordion(n,d,1500 if b<28 else 2200),[(0,1.9,list(ch[1:]),.8),(2,1.9,list(ch[1:]),.7)],b)   # hinted at first, soft and dark
    # one build, one drop. the beat keeps going under it
    s.add('fx',riser(8*s.b,300,7000),D-8,.35); s.seq('roll',C3,'o...o...o...o...o.o.o.o.o-o-x-x-',D-8,D,.6,.2); s.seq('roll',C1,'................o...o...o.o.o.o.',D-8,D,.5,-.2)
    s.add('fx',crash(1.2),D,.40)
    for q,n in ((3,67),(3.25,69),(3.5,71),(3.75,74)): s.add('riff',marimba(n,.2),D-4+q,.5,.22)            # little run up into the drop
    s.add('conga',C1,47.75,.5,.35)
    q=s.curve([(0,.87),(D-.3,.87),(D,1.),(47.4,1.),(48,.87)])[:,None]                       # the drop gets a little more than its new layers
    for k in s.bus:
        if k!='fx': s.bus[k]*=q
    return s
LEVEL=dict(kick=-18,rim=-30,snare=-30,bell=-31,shaker=-31,conga=-21.5,clap=-24,bass=-17,guitar=-21,riff=-19.5,riff_low=-25,acc=-19.5,acc_pad=-28,roll=-29,fx=-30)
SPACE=dict(guitar=(.14,0),riff=(.2,.10),riff_low=(.2,0),acc=(.18,0),acc_pad=(.3,0),conga=(.14,0),rim=(.15,0),clap=(.15,0),snare=(.1,0),roll=(.2,0),fx=(.2,0)); LOW=dict(guitar=140,riff=200,riff_low=150,acc=250,acc_pad=250,shaker=2500,fx=300,roll=140,conga=110,clap=500,rim=300)
PUMP=(.22,.12); ROOM=(.7,.8); MUSIC=1.4; FX=.8; MOTOR=.3
# ------------------------------------------------------------- the real sounds on top
def log(f): P=np.load(f'{HERE}/data/{f}.npz')['P']; return P[:,0],P[:,18:22]
SCALE=[67,69,72,74,76,79,81,84]
def effects(m):
    # motors: turns per second out of the flight logs at the moment on screen
    x1,x2,x3=log('x1'),log('x2'),log('x3'); ts=np.arange(0,DUR,.02); rps=np.zeros((len(ts),4)); g=np.zeros(len(ts))
    for a,b,(T,R),f,v in ((0.,34/30,x3,lambda t:171.28+.85*t,.6),(4.6,6.8,x3,lambda t:78.75+t,.55),(15.,17.2,x3,lambda t:141.1+1.8*t,.6),(18.9,22.8,x3,lambda t:171.35+3*t,.6),(22.8,24.8,x3,lambda t:175+.8*t,.75),(6.8,10.7,x2,lambda t:230.36+(t-.75)*1.55,.5),(10.7,12.9,x1,lambda t:194.36+t,.32)):
        k=(ts>=a)&(ts<b); u=ts[k]-a; rps[k]=np.stack([np.interp(f(u),T,R[:,i]) for i in range(4)],1); g[k]=v*(np.clip(u/.05,0,1) if a else 1)*np.clip((b-a-u)/.05,0,1)
    k=ts>=26.22; w=ts[k]-26.22; rps[k]=(461*w)[:,None]; g[k]=.6*np.clip(w/.3,0,1)             # the motors start under grape 56 and run into the first frame
    k=(ts>=22.27)&(ts<22.8); g[k]*=np.linspace(1,.8,k.sum()); m.motors(ts,rps,np.ones(len(ts)),g)
    # grapes: one note higher each time
    for t,n in ((1.37,72),(1.95,74),(2.50,76)): m.add(plop(n),t,.42,.05,'fx',.12)
    for i,n in enumerate(SCALE): m.add(plop(n),12.9+.12+.07+.235*i,.42,(-.2,.2)[i%2],'fx',.12)
    m.add(plop(86),18.42+.06,.50,0,'fx',.25)                                             # number 56
    m.play('hits/perc_snap',25.75,.45,0,5); m.add(plop(79),25.75,.42,0,'fx',.1); m.add(plop(72),26.28,.48,0,'fx',.15)          # out of the cheeks, into the bowl
    # weighing, take-offs, wind, and the big one coming back down
    m.play('hits/metalclick',2.88,.30,-.4); m.play('hits/metalclick',3.55,.30,.4,2)
    for t in (.12,4.95,15.3,19.5): m.whoosh(t,.22,2)
    for i,(t,n) in enumerate(((22.90,64),(23.52,67),(24.18,72))): m.add(marimba(n+12,.3),t,.30,.3,'fx',.2)                       # the power bar fills up
    m.hit('card',22.27,.55,0,-4); m.play('hits/punch_heavy_000',22.27,.45,0,-5); m.rain('drone',22.30,.35,5,.10)
    m.wind(np.array([0,7.3,7.65,8.7,10.7,12.7,12.95,26.7]),np.array([0,0,1.5,1.3,1.2,1.,0,0])); m.whoosh(7.55,.6,-4,-.9,.9); m.whoosh(8.9,.35,-1,-.2,.9)
