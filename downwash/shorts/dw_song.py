"""The drone above a drone short. One song, one tempo (120), one drop: the little one goes down at 16.0 s. The same song under all five openings.
FEEL: a sly autumn stroll that gets out of hand. STYLE: electro swing.
BAND: clarinet riff, plunger trumpet answers, stride piano, pumping swing guitar, upright bass, four on the floor. On the drop a synth bass doubles the upright and a trombone slides down with the drone.
10 bars, D minor. The riff keeps its rhythm all the way, the chords move under it.
python3 kit.py make dw_song.py out video.mp4     (OPENING=B picks which opening's sounds lie on top)
The band is played by fluidsynth with the MuseScore General sound bank (MIT licence)."""
import sys,os,subprocess,tempfile,struct; sys.path.insert(0,os.environ.get('SOUND_KIT','/mnt/project-files/shorts/sound_kit'))
from dronesound import *; from synth import *; from kit import track
HERE=os.path.dirname(os.path.abspath(__file__)); BT=.5; DUR=40*BT; DROP=32*BT; BEATS=40; NR=np.random.default_rng(23); OPENING=os.environ.get('OPENING','A')
BANK=next(f for f in ('/usr/share/sounds/sf3/MuseScore_General_Full.sf3','/usr/share/sounds/sf3/MuseScore_General.sf3','/usr/share/sounds/sf2/FluidR3_GM.sf2') if os.path.exists(f)); SW=.16
norm=lambda x:x/max(np.abs(x).max(),1e-9); sw=lambda p:p//2+(.5+SW if p%2 else 0)      # position in swung eighths -> beat
# ------------------------------------------------------------- the band: a small MIDI file per player
def play(prog,L,bends=(),drum=False):
    """L: (beat, length, note, velocity 0..1). bends: (beat, semitones), 12 is the most. one stereo take, beat 0 at sample 0"""
    ev=[(0,0,bytes([0xC0,prog]))]+[(0,0,bytes([0xB0,c,v])) for c,v in ((101,0),(100,0),(6,12),(38,0),(7,110),(91,0),(93,0))]
    for b,d,n,v in L:
        b=max(0,b+NR.normal(0,.008)) if b>0 else 0; k=int(np.clip(127*v*NR.uniform(.94,1.04),1,127)); ev+=[(int(b*480),2,bytes([0x90,int(n),k])),(int((b+d)*480),1,bytes([0x80,int(n),0]))]
    for b,s in bends: q=int(np.clip(8192+8191*s/12,0,16383)); ev.append((int(b*480),1,bytes([0xE0,q&127,q>>7])))
    ev.sort(key=lambda e:e[:2]); o=b'\0\xff\x51\x03'+struct.pack('>I',int(BT*1e6))[1:]; t=0
    def vl(n):
        r=[n&127]; n>>=7
        while n: r.append(n&127|128); n>>=7
        return bytes(r[::-1])
    for q,_,m in ev: o+=vl(q-t)+m; t=q
    o+=vl(480*3)+b'\xff\x2f\0'
    with tempfile.TemporaryDirectory() as D:
        open(D+'/a.mid','wb').write(b'MThd'+struct.pack('>IHHH',6,0,1,480)+b'MTrk'+struct.pack('>I',len(o))+o)
        subprocess.run(['fluidsynth','-ni','-q','-g','.6','-r',str(SR),'-R','0','-C','0','-F',D+'/a.wav',BANK,D+'/a.mid'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); import soundfile as sf; x,_=sf.read(D+'/a.wav')
    return norm(x.astype(float))
# ------------------------------------------------------------- the notes
CH=[(38,(53,57,59,62)),(38,(53,57,59,62)),(43,(55,58,62,64)),(45,(55,57,61,64)), (38,(53,57,59,62)),(46,(53,56,58,62)),(45,(55,57,61,64)),(45,(55,58,61,64)), (38,(53,57,59,62)),(46,(53,56,58,62))]
WALK=[(38,41,45,47),(50,48,47,45),(43,46,50,46),(45,49,52,49),(38,41,45,47),(46,50,53,50),(45,43,41,40),(45,49,52,49),(38,41,45,47),(46,50,45,49)]
R=[(0,.5),(1,.62),(3,.95),(5,.3),(6,.5),(7,.3)]                                                # the riff's rhythm, in swung eighths
TUNE=[(69,74,77,76,74,71),(69,74,77,81,80,81),(70,74,79,77,76,74),(73,76,79,77,76,73),(69,74,77,76,74,71),(70,74,80,79,77,74),(73,76,81,79,77,76),(76,79,82,81,79,76),(81,86,89,88,86,83),(82,86,89,88,85,81)]
A7=(45,(55,57,61,64)); at=lambda i,q:A7 if i==9 and q>=2 else CH[i]                    # the last half bar turns back to the start
def riff(i,lift=0,g=1.): return [(4*i+sw(p),d,n+lift,g*(.98 if p in(3,0) else .84)) for (p,d),n in zip(R,TUNE[i])]
def song():
    s=track(DUR,BEATS,DROP); D,Z=s.drop,40; assert (D,s.first)==(32,0),(D,s.first)
    K=kick(150,50,.17,.6,1.6); SN=norm(load('drums/drum_snare_hard').mean(1)); C=norm(clap().mean(1) if clap().ndim>1 else clap()); SG=norm(load('drums/drum_snare_soft').mean(1))[:int(.09*SR)]*env(int(.09*SR),.001,.05)[:,0]
    HC=load('drums/drum_cymbal_closed').mean(1); HO=load('drums/drum_cymbal_open').mean(1)[:int(.26*SR)]*env(int(.26*SR),.001,.10)[:,0]; RD=load('drums/drum_cymbal_soft').mean(1)[:int(.5*SR)]*env(int(.5*SR),.001,.3)[:,0]
    # drums, frame 0 to the end: four on the floor, a snare on two and four, swung hats
    s.seq('kick',K,'x',0,Z,1.,div=1,duck=True); s.seq('snare',SN,'.x',0,Z,1.,.03,div=1); s.seq('clap',C,'.x',0,Z,1.,-.03,div=1)
    for b in range(0,Z,4): s.seq('ghost',SG,'...o.x.o' if b%8 else '.o...o.x',b,b+4,.9,.10,div=2,swing=2*SW)
    s.seq('hat',lambda:HC,'xx',0,Z,.8,.3,div=2,swing=2*SW); s.seq('hat',lambda:HC,'.x.x.x.x',D,Z,.45,-.3,div=4,swing=.3); s.seq('open',lambda:HO,'.x',0,Z,.8,.25,div=2,swing=2*SW); s.seq('ride',lambda:RD,'x.xx',8,Z,.7,-.35,div=2,swing=2*SW)
    # upright bass, stride piano, swing guitar
    b_,p_,g_=[],[],[]
    for i,((r,c),w) in enumerate(zip(CH,WALK)):
        b_+=[(4*i+q,.85,n-0,.95 if q%2==0 else .84) for q,n in enumerate(w)]+[(4*i+sw(7),.25,w[3]+(1 if i%2 else -1),.62)]
        p_+=[(4*i+q,.40,n,.80) for q in (0,2) for n in ((lambda z:(z,z+12))(r if q==0 else 45 if i==9 else r+7))]+[(4*i+q,.22,n+12,.72) for q in (1,3) for n in at(i,q)[1]]+[(4*i+sw(3),.16,n+12,.52) for n in c[1:]]
        g_+=[(4*i+q+.012*k,.20 if q%2 else .13,n,.86 if q%2 else .60) for q in range(4) for k,n in enumerate(at(i,q)[1])]+[(4*i+sw(7),.10,n,.5) for n in at(i,3)[1]]
    s.add('bass',play(32,b_),0); s.add('piano',play(0,p_),0); s.add('guitar',play(25,g_),0)
    # the riff: one clarinet, a second a third above from the big drone on, trumpet and piano join it on the drop
    s.add('riff',play(71,sum((riff(i) for i in range(10)),[])),0,1.,-.15); th=lambda n,i:n+{0:4,5:4,8:2,9:5 if i==8 else 4,10:4}.get(n%12,3)
    s.add('riff2',play(71,[(b,d,th(n,i)-12,v*.85) for i in (5,6,7,8,9) for b,d,n,v in riff(i)]),0,1.,.35)
    s.add('riff3',play(56,sum((riff(i,-12,.95) for i in (8,9)),[])),0,1.,.12)
    # plunger trumpet answers in the gaps
    A={1:(74,77),2:(74,70),3:(73,76),4:(74,77),5:(77,74),6:(73,69),7:(76,79),8:(74,77),9:(74,73)}
    s.add('wah',play(59,[(4*i+q,.22,n,.95) for i,(x,y) in A.items() for q,n in ((sw(4)+0,x),(sw(4)+.66,y))]),0,1.,.4)
    # one build of two bars, one drop. the synth bass is already there, quiet, under the build
    s.notes('synth',lambda n,d:reese(n,d,.16,700,1.9),[(4*i+sw(p),.30 if p%2 else .42,WALK[i][min(3,p//2)]-0,1. if i>=8 else .38+.12*(i-6)) for i in (6,7,8,9) for p in (0,1,3,4,6,7)])
    s.notes('saw',lambda n,d:pluck(n,d,1300,5.,.14),[(4*i+sw(p),.2,[n+12 for n in at(i,p//2)[1]],1. if i>=8 else .35) for i in (7,8,9) for p in (1,3,5,7)],0,1.,-.1)
    s.add('slide',play(57,[(D-.6,.55,50,.8),(D,3.6,62,1.),(D+4,3.0,57,.95)],[(0,0),(D-.62,0)]+[(D-.02,0)]+[(D+.3+q/40*3.2,-12*(q/40)**1.25) for q in range(41)]+[(D+3.8,0)]+[(D+4.4+q/40*2.6,-9*(q/40)**1.2) for q in range(41)]+[(D+7.6,0)]),0,1.,-.3)
    s.seq('roll',SG,'x.x.x.x.',D-8,D-4,.45,0.,swing=.2); s.seq('roll',SG,'xoxoxoxo',D-4,D-2,.75,0.); s.seq('roll',SG,'xxxxxxxx',D-2,D,1.,0.)
    s.add('fx',riser(4*BT,300,7000,.5),D-4,.6); s.add('fx',crash(1.1),D,.55); s.add('fx',crash(.7),0,.25)
    return s
LEVEL=dict(kick=-16.5,snare=-22,clap=-24,ghost=-29,hat=-29,open=-28,ride=-32,bass=-17,piano=-21.5,guitar=-23,riff=-17.5,riff2=-23,riff3=-21.5,wah=-21,synth=-21,saw=-26,slide=-21.5,roll=-28,fx=-29)
SPACE=dict(snare=(.10,0),clap=(.15,0),riff=(.13,.05),riff2=(.13,0),riff3=(.12,0),wah=(.15,.08),piano=(.08,0),guitar=(.06,0),slide=(.14,0),fx=(.15,0),saw=(.12,.08))
LOW=dict(riff=250,riff2=250,riff3=250,wah=350,piano=110,guitar=220,hat=3000,open=2500,ride=3000,roll=180,fx=300,snare=130,clap=400,ghost=250,saw=300,slide=90,synth=60)
PUMP=(.22,.12); ROOM=(.40,.65); MUSIC=1.4; FX=.85; MOTOR=.17
# ------------------------------------------------------------- the real sounds on top
def log(f): d=np.load(f'{HERE}/data/{f}.npz'); return d['t'],d['lo'][:,10:14],d['up'][:,10:14]
o_=2.; SA,TO,WH,SI,BI,MO,FA=2.,4.,5.5,8.,10.,12.,14.
def rustle(m,t,dur,n,g,p=0.,wide=.8):
    """dry leaves: many tiny crisp scrapes, thick at first"""
    for u in np.sort(NR.random(n))**1.4:
        k=int(NR.uniform(.006,.035)*SR); x=filt(NR.normal(size=k),NR.uniform(1500,3500),NR.uniform(6000,12000))*np.exp(-np.arange(k)/k*4)*NR.choice([1,1,1,2.2]); m.add(x*env(k,.001,.003)[:,0],t+u*dur,g*NR.uniform(.3,1)*.16,np.clip(p+NR.uniform(-wide,wide),-1,1),'fx',.08)
def effects(m):
    L={f:log(f) for f in ('f1','f2','f3','b4')}; ts=np.arange(0,DUR,.01)
    V={(w,f):[np.tile(np.median(L[f][k],0),(len(ts),1)),np.zeros(len(ts))] for f in L for k,w in ((1,'lo'),(2,'up'))}; rate=np.ones(len(ts))
    def seg(a,b,f,T,vl,vu,r=1.):
        q=(ts>=a)&(ts<b); u=ts[q]-a; e=np.clip(u/.04+(a==0),0,1)*np.clip((b-a-u)/.04+(b>=DUR),0,1); rate[q]=r
        for w,k,v in (('lo',1,vl),('up',2,vu)): V[w,f][0][q]=np.stack([np.interp(T+r*u,L[f][0],L[f][k][:,i]) for i in range(4)],1); V[w,f][1][q]=v*e
    dict(A=lambda:seg(0,o_,'f1',1.5,.7,.6),B=lambda:seg(0,o_,'b4',6.12,1.,.5),C=lambda:seg(0,o_,'b4',3.05,.6,1.1),D=lambda:seg(0,o_,'f1',6.45,.7,.6,.5),E=lambda:seg(0,o_,'b4',3.45,.0,.45))[OPENING]()
    seg(SA,TO,'f1',3.95,.7,.6); seg(TO,WH,'f1',4.6,.25,.9); seg(WH,SI,'f1',4.25,.8,.5); seg(SI,BI,'f2',3.55,.8,.7); seg(BI,MO,'f3',1.75,.85,.9); seg(MO,FA,'f3',3.75,.5,1.); seg(FA,16.,'b4',2.1,.3,1.); seg(16.,DUR,'b4',4.1,1.,.9)
    [m.motors(ts,X,rate,g,arm=(-.35,.35,-.2,.2) if w=='lo' else (.3,-.3,.15,-.15)) for (w,f),(X,g) in V.items() if g.max()>0]
    # the openings: leaves blow off the lens, then what each one shows
    m.whoosh(.10,.45,2,-.4,.5); rustle(m,0,.35,60,.9)
    if OPENING=='A': m.whoosh(1.05,.35,-1,.4,-.4)
    if OPENING=='B': m.whoosh(.75,.45,-7,.2,-.2); rustle(m,.4,1.5,60,.5); m.play('hits/cloth3',.55,.3,-.3)
    if OPENING=='C': m.whoosh(.55,.55,-9,-.5,.5); rustle(m,.6,1.3,50,.5)
    if OPENING=='D': m.play('hits/perc_snap',1.0,.4,-.3,4); m.play('hits/perc_snap',1.25,.4,.3,-3)
    if OPENING=='E': [m.play(f'hits/card_shove_{k}',a,.35,-.3,-2) for k,a in ((1,.30),(3,.80))]; m.whoosh(1.0,.6,-6,-.3,.4); rustle(m,.85,1.1,160,1.)
    # the shared part
    m.whoosh(SA+.10,.35,0,-.4,.4); m.whoosh(TO+.10,.35,2,.4,-.4); m.play('hits/perc_snap2',TO+.45,.35,.2,6)
    m.whoosh(WH+.40,.45,-3,-.1,.1); rustle(m,WH+.4,2.0,70,.5); m.whoosh(WH+1.45,.35,-1,.1,-.1); m.play('hits/perc_snap',WH+1.40,.35,0,2)
    for a,st in ((SI,-2),(BI,-4)): m.whoosh(a+.15,.45,st,-.5,.5); m.play('hits/generic_light_001',a+.35,.35,0,st)
    m.whoosh(MO+.10,.35,-3,.4,-.4); rustle(m,MO+.3,1.6,60,.45)
    m.whoosh(FA+.45,.65,-9,-.6,.4); rustle(m,FA+.6,1.4,140,.9); m.play('hits/cloth2',FA+.5,.35,-.4)
    m.whoosh(16.12,.55,-7,0,0); rustle(m,16.0,2.0,110,.7); m.whoosh(17.9,.40,-5,.2,-.2); m.play('hits/cloth4',18.8,.3,-.4); rustle(m,18.4,1.1,110,.7); m.whoosh(19.72,.55,1,.5,-.3); rustle(m,19.46,.5,90,.9)
